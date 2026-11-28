"""One fixed, local CPU research ablation; never writes product sessions/results.

Run from the repo root: .venv/Scripts/python.exe tools/local_ball_ablation.py run
Outputs must be new. Raw detections and all-frame visual sheets stay in data/.
The report is a standalone research format, not the API result contract.
"""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import sys
import time
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cv.src.contract import MODEL_SHA256, Settings, code_hash, json_hash, sha256

INDICES = (0, 3, 6, 8)
FROZEN = "1b851ba92c3a823afcdb7e97148e4cb6c45fef24de7b605b4e2bddcc0e311a4e"
YOLO_HASH = "85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5"
BASE = ROOT / "docs/evidence/game-baseline-2026-11-27-inference"
RAW = ROOT / "data/local-ball-2026-11-27"
DOC = ROOT / "docs/evidence/local-ball-2026-11-27"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False), encoding="utf-8")


def rows(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def class_ids(names, labels):
    found = {i: name.strip().lower() for i, name in names.items()
             if name.strip().lower() in labels}
    if set(found.values()) != set(labels):
        raise ValueError(f"Missing model classes: {labels}, actual: {names}")
    return found


def replace_balls(original, balls):
    # Retain every saved hoop, in order, including bad geometry. No confidence pooling.
    return [d for d in original if d["class"] == "hoop"] + balls


def aligned(log, pts):
    if len(log) != len(pts) or any(r["frame"] != i or r["timestamp_seconds"] != pts[i]
                                   for i, r in enumerate(log)):
        raise ValueError("Frame/PTS mismatch")


def frozen_files():
    manifest = read(ROOT / "docs/evidence/automatic-analysis-source-2026-11-27.json")
    actual = {r["path"]: sha256(ROOT/r["path"]) for r in manifest["files"]}
    if any(actual[r["path"]] != r["sha256"] for r in manifest["files"]):
        raise ValueError("Frozen 69-file source manifest mismatch")
    if code_hash() != FROZEN:
        raise ValueError("Frozen CV source mismatch")
    return actual


def replay(log, scenes, media):
    from cv.src.pipeline import make_tracker, process_observation
    from cv.src.shots import ShotAnalyzer
    settings = Settings()
    tracker = make_tracker(settings, media)
    analyzer = ShotAnalyzer(media["fps"], .25)
    tracks, states, events = [], [], []
    for row, scene in zip(log, scenes):
        i, timestamp = row["frame"], row["timestamp_seconds"]
        if scene["boundary"]:
            interrupted = analyzer.finish("Scene boundary interrupts shot evidence.", i-2)
            if interrupted:
                events.append({**interrupted, "scene_id": scene["scene_id"]-1})
            next_id = analyzer.next_id
            analyzer = ShotAnalyzer(media["fps"], .25)
            analyzer.next_id = next_id
            tracker = make_tracker(settings, media)
        detections = [] if scene["transition"] else row["detections"]
        track, state, event = process_observation(tracker, analyzer, i, timestamp, detections)
        common = {"frame": i, "timestamp_seconds": timestamp}
        tracks.append({**common, **track})
        states.append({**common, "state": state})
        if event:
            events.append({**event, "scene_id": scene["scene_id"]})
    final = analyzer.finish("Video ended before outcome evidence was complete.", len(log)-1)
    if final:
        events.append({**final, "scene_id": scenes[-1]["scene_id"]})
    return tracks, states, events


def inventory(log, tracks):
    ball = {r["frame"] for r in log if any(d["class"] == "basketball" for d in r["detections"])}
    hoop = {r["frame"] for r in log if any(d["class"] == "hoop" for d in r["detections"])}
    return {"ball_frames": len(ball), "hoop_frames": len(hoop), "both_frames": len(ball & hoop),
            "observed_track_frames": sum(r["status"] == "observed" for r in tracks),
            "unselected_ball_frames": sorted(ball-{r["frame"] for r in tracks if r["status"] == "observed"})}


def event_key(events):
    outcomes = {"possible_make": "made", "possible_miss": "missed", "unknown": "unknown"}
    return [(e["start_frame"], e["end_frame"], outcomes[e["outcome"]], e["reason"]) for e in events]


def sheets(frames, baseline, variant, target):
    import cv2
    import numpy as np
    tiles = []
    for i, frame in enumerate(frames):
        panels = [frame.copy() for _ in range(3)]
        for panel, label, log in zip(panels, ("original", "E-BARD", "YOLO ball + saved hoop"), (None, baseline, variant)):
            if log:
                for d in log[i]["detections"]:
                    x1,y1,x2,y2 = (round(v) for v in d["bbox"])
                    color = (0,255,255) if d["class"] == "basketball" else (0,255,0)
                    cv2.rectangle(panel, (x1,y1), (x2,y2), color, 1)
            cv2.putText(panel, f"{i} {label}", (3,14), cv2.FONT_HERSHEY_SIMPLEX, .35, (255,255,255), 1)
        tiles.append(np.hstack(panels))
        if len(tiles) == 8 or i == len(frames)-1:
            if not cv2.imwrite(str(target/f"frames-{i-len(tiles)+1:03d}-{i:03d}.jpg"), np.vstack(tiles)):
                raise ValueError("Sheet write failed")
            tiles.clear()


def run():
    started = time.monotonic()
    # Validate weights and frozen source BEFORE deserializing either model.
    source = frozen_files()
    weights = {"ebard": ROOT/"cv/models/ebard-yolov8n.pt", "yolo11s": ROOT/"cv/models/yolo11s.pt"}
    hashes = {k: sha256(p) for k,p in weights.items()}
    if hashes != {"ebard": MODEL_SHA256, "yolo11s": YOLO_HASH} or weights["yolo11s"].stat().st_size != 19313732:
        raise ValueError("Untrusted weights")
    RAW.mkdir(exist_ok=False)
    DOC.mkdir(exist_ok=False)
    os.environ["YOLO_CONFIG_DIR"] = str(RAW)
    os.environ["YOLO_OFFLINE"] = "true"
    from ultralytics import YOLO
    import ultralytics
    import av
    from cv.src.media import inspect_video
    from cv.src.scenes import SceneDetector
    from tools.game_baseline import eligibility, errors
    baseline = read(BASE/"report.json")
    if baseline["code_sha256"] != FROZEN or baseline["settings"] != Settings().to_dict():
        raise ValueError("Baseline configuration mismatch")
    report = {"kind": "non-production two-model local ball ablation", "indices_predeclared": INDICES,
              "labels": "Publisher clip classes only; filename groups provisional; development-only; assistant review provisional.",
              "weight_sha256": hashes, "wrapper_sha256": sha256(__file__), "frozen_source": source,
              "baseline_report_sha256": sha256(BASE/"report.json"), "config": {**Settings().to_dict(), "device": "cpu", "replacement": "all YOLO sports-ball boxes + all exact saved E-BARD hoops"},
              "versions": {k: importlib.metadata.version(k) for k in ("torch", "ultralytics", "av", "opencv-python", "numpy")},
              "ultralytics_python_sha256": {str(p.relative_to(Path(ultralytics.__file__).parent)): sha256(p) for p in sorted(Path(ultralytics.__file__).parent.rglob("*.py"))},
              "clips": []}
    report["config_sha256"] = json_hash(report["config"])
    save(DOC/"predeclared-recipe.json", report)
    ebard = YOLO(str(weights["ebard"]))
    ebard_ids = class_ids(ebard.names, {"basketball", "hoop"})
    model = YOLO(str(weights["yolo11s"]))
    ids = class_ids(model.names, {"sports ball"})
    report["model_names"] = {"ebard": ebard.names, "yolo11s": model.names}
    report["selected_classes"] = {"ebard": ebard_ids, "yolo11s": ids}
    for index in INDICES:
        record = {"index": index, "status": "started"}
        report["clips"].append(record)
        try:
            row = baseline["source_manifest"]["clips"][index]
            record.update(source_class=row["source_class"], source_file=row["source_file"], video_sha256=row["sha256"])
            excluded = eligibility(row, set())
            if excluded:
                record.update(status="excluded", reason=excluded)
                continue
            video = Path(row["path"])
            if sha256(video) != row["sha256"]:
                raise ValueError("Video hash mismatch")
            old = BASE/f"{index:02d}-{video.stem}"
            manifest = read(old/"manifest.json")
            if not manifest["complete"] or any(sha256(old/n) != h for n,h in manifest["artifacts"].items()):
                raise ValueError("Saved artifact hash mismatch")
            record["baseline_artifacts_sha256"] = {**manifest["artifacts"], "manifest.json": sha256(old/"manifest.json")}
            media = inspect_video(video)
            if media != read(old/"media.json"):
                raise ValueError("Saved PTS/media mismatch")
            original, saved_scenes = rows(old/"detections.jsonl"), rows(old/"scenes.jsonl")
            aligned(original, media["pts_seconds"])
            aligned(saved_scenes, media["pts_seconds"])
            target = RAW/f"{index:02d}-{video.stem}"
            target.mkdir()
            frames, variant, raw = [], [], []
            scene_detector = SceneDetector()
            with av.open(str(video)) as container:
                for i, decoded in enumerate(container.decode(video=0)):
                    if float(decoded.pts*decoded.time_base) != media["pts_seconds"][i]:
                        raise ValueError("Inference PTS changed")
                    frame = decoded.to_ndarray(format="bgr24")
                    frames.append(frame)
                    if scene_detector.update(frame) != {k:v for k,v in saved_scenes[i].items() if k not in {"frame", "timestamp_seconds"}}:
                        raise ValueError("Scene decisions changed")
                    result = model.predict(frame, imgsz=704, conf=.25, device="cpu", classes=list(ids), verbose=False, stream=False)[0]
                    boxes = [{"class_id": int(b.cls.item()), "class_name": ids[int(b.cls.item())], "confidence": float(b.conf.item()), "bbox": b.xyxy[0].tolist()} for b in result.boxes]
                    common = {"frame": i, "timestamp_seconds": media["pts_seconds"][i]}
                    raw.append({**common, "sports_ball_boxes": boxes})
                    balls = [{"class": "basketball", "confidence": round(b["confidence"],4), "bbox": [round(v,2) for v in b["bbox"]]} for b in boxes]
                    variant.append({**common, "detections": replace_balls(original[i]["detections"], balls)})
                    if i % 50 == 0:
                        print(f"index {index} frame {i}/{media['frames']}", flush=True)
            aligned(variant, media["pts_seconds"])
            report["effective_predict_args"] = vars(model.predictor.args)
            old_tracks, old_states, old_events = replay(original, saved_scenes, media)
            if old_tracks != rows(old/"tracks.jsonl") or old_states != rows(old/"states.jsonl"):
                raise ValueError("Baseline replay differs from saved track/state")
            expected = read(old/"result.json")["events"]
            expected_keys = [(round(e["start_seconds"]*media["fps"]), round(e["end_seconds"]*media["fps"]), e["outcome"], e["reason"]) for e in expected]
            if event_key(old_events) != expected_keys:
                raise ValueError("Baseline replay decisions changed")
            tracks, states, events = replay(variant, saved_scenes, media)
            for name, data in (("baseline-detections",original), ("variant-detections",variant), ("sports-ball-raw",raw), ("variant-tracks",tracks), ("variant-states",states), ("scenes",saved_scenes)):
                (target/f"{name}.jsonl").write_text("".join(json.dumps(r,allow_nan=False)+"\n" for r in data), encoding="utf-8")
            save(target/"media.json", media)
            sheets(frames, original, variant, target)
            def counts(ev):
                mapped = [{"outcome": {"possible_make":"made", "possible_miss":"missed", "unknown":"unknown"}[e["outcome"]]} for e in ev]
                return errors(row["source_class"], mapped)
            record.update(status="complete", frames=len(frames), baseline_replay_exact=True, scene_replay_exact=True,
                          baseline={"availability": inventory(original,old_tracks), "events": old_events, "accounting": counts(old_events)},
                          variant={"availability": inventory(variant,tracks), "events": events, "accounting": counts(events)},
                          decisions_changed=event_key(old_events)!=event_key(events), raw_directory=str(target.relative_to(ROOT)),
                          artifacts_sha256={p.name:sha256(p) for p in sorted(target.iterdir())})
            print(index, record["baseline"]["availability"], record["variant"]["availability"], event_key(events), flush=True)
        except Exception as exc:
            record.update(status="failed", reason=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())
        finally:
            save(DOC/"progress.json", report)
    if frozen_files() != source or sha256(__file__) != report["wrapper_sha256"] or {k:sha256(p) for k,p in weights.items()} != hashes:
        raise ValueError("Source or weights changed during experiment")
    report.update(elapsed_seconds=time.monotonic()-started, frozen_source_unchanged=True,
                  denominator={"attempted": len(INDICES), **{s:sum(c["status"]==s for c in report["clips"]) for s in ("complete","excluded","failed")}})
    save(DOC/"report.json", report)


class GuardTests(unittest.TestCase):
    def test_names_derived_and_missing_rejected(self):
        self.assertEqual(class_ids({9:" sports ball ", 2:"person"}, {"sports ball"}), {9:"sports ball"})
        with self.assertRaises(ValueError):
            class_ids({0:"basketball"}, {"sports ball"})

    def test_replacement_retains_all_hoops_without_pooling(self):
        hoops = [{"class":"hoop", "bbox":[1,2,3,4], "confidence":.3}, {"class":"hoop", "bbox":[5,6,7,8], "confidence":.8}]
        ball = {"class":"basketball", "bbox":[9,10,11,12], "confidence":.4}
        self.assertEqual(replace_balls([ball,*hoops], []), hoops)
        self.assertEqual(replace_balls([ball,*hoops], [ball]), [*hoops,ball])

    def test_alignment_rejects_drift_missing_and_reordered(self):
        log = [{"frame":0,"timestamp_seconds":0}, {"frame":1,"timestamp_seconds":.04}]
        aligned(log, [0,.04])
        for bad in ([0,.05], [0], [.04,0]):
            with self.assertRaises(ValueError):
                aligned(log,bad)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "check"))
    args = parser.parse_args()
    if args.command == "check":
        unittest.main(argv=[sys.argv[0]])
    else:
        run()
