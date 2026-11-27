"""Replay saved development detections without inference or changing old labels."""
import argparse
import importlib.util
import json
import math
from pathlib import Path
import subprocess

from cv.src.contract import sha256
from cv.src.candidate_tracker import CandidateTracker
from cv.src.evaluate_shots import compare_attempts, validate_review
from cv.src.shots import ShotAnalyzer
from cv.src.tracker import BallTracker, box_center

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    ("threemade", "cv/output/threemade", "cv/experiments/shot-review.json"),
    ("threemiss", "cv/output/threemiss", "cv/experiments/shot-review.json"),
    ("threepointshootout25", "cv/output/m3-threepointshootout25/model-detections", "cv/experiments/threepointshootout25-review.json"),
    ("threemade", "cv/output/m3-made/recovered-detections", "cv/experiments/shot-review.json"),
    ("threemiss", "cv/output/m3-miss/recovered-detections", "cv/experiments/shot-review.json"),
    ("threepointshootout25", "cv/output/m3-threepointshootout25/recovered-detections", "cv/experiments/threepointshootout25-review.json"),
]


def load_class(path, name):
    spec = importlib.util.spec_from_file_location(name + "_snapshot", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, name)


def replay(rows, metadata, tracker, analyzer):
    tracks, states, events = [], [], []
    for index, row in enumerate(rows):
        timestamp = index / metadata["fps"]
        if row["frame"] != index or abs(row["timestamp_seconds"] - timestamp) > .001:
            raise ValueError("Misaligned detection log")
        if isinstance(tracker, BallTracker):
            track = tracker.update(row["detections"])
        else:
            track = tracker.update(row["detections"], timestamp, shot_active=analyzer.active is not None)
        state, event = analyzer.update(index, track, row["detections"])
        tracks.append({"frame": index, "timestamp_seconds": timestamp, **track})
        states.append({"frame": index, "state": state})
        if event:
            events.append(event)
    final = analyzer.finish("Input ended", len(rows)-1)
    if final:
        events.append(final)
    return tracks, states, events


def window_diagnostics(rows, tracks, windows):
    result = []
    for start, end in windows:
        near_balls, near_tracks = [], []
        for row, track in zip(rows[start:end+1], tracks[start:end+1]):
            hoops = [d for d in row["detections"] if d["class"] == "hoop"]
            if not hoops:
                continue
            hoop = max(hoops, key=lambda d: d["confidence"] or 0)
            left, top, right, _ = hoop["bbox"]
            width, cx = right-left, (left+right)/2
            def near(center):
                return abs(center[0]-cx) <= 2*width and -3*width <= center[1]-top <= 2*width
            for ball in row["detections"]:
                if ball["class"] == "basketball" and near(box_center(ball)):
                    x, y = box_center(ball)
                    near_balls.append({"frame": row["frame"], "seconds": row["timestamp_seconds"],
                        "center": [x, y], "hoop_bbox": hoop["bbox"], "x": (x-cx)/width,
                        "y": (y-top)/width, "source": ball.get("source", "model")})
            if track["status"] == "observed" and near(track["center"]):
                near_tracks.append(row["frame"])
        result.append({"window": [start, end], "near_ball_observations": near_balls,
            "frames_with_near_ball": len({p["frame"] for p in near_balls}),
            "near_observed_track_frames": near_tracks,
            "note": "Location/presence only, not ball identity or outcome labels"})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--before", type=Path, required=True, help="Preserved candidate source")
    p.add_argument("--shots-before", type=Path, required=True, help="Preserved shot analyzer source")
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    before = load_class(args.before, "CandidateTracker")
    shots_before = load_class(args.shots_before, "ShotAnalyzer")
    report = {"cwd": str(Path.cwd()), "head": subprocess.check_output([
        "git", "-c", f"safe.directory={ROOT.as_posix()}", "rev-parse", "HEAD"], text=True).strip(),
        "clock": "historical frame/FPS, not validated presentation timestamps",
        "scope": "Original provisional development labels; temporal match is not ball identity or held-out accuracy",
        "code_sha256": {str(path): sha256(path) for path in [args.before, args.shots_before, ROOT/"cv/src/candidate_tracker.py", ROOT/"cv/src/shots.py", ROOT/"cv/src/tracker.py", ROOT/"cv/src/evaluate_shots.py", Path(__file__)]},
        "runs": []}
    for clip_name, directory, review_path in SOURCES:
        directory, review_path = ROOT/directory, ROOT/review_path
        summary_path, detection_path = directory/"summary.json", directory/"detections.jsonl"
        metadata = json.loads(summary_path.read_text())
        review = json.loads(review_path.read_text())
        clip = next(c for c in review["clips"] if c["name"] == clip_name)
        attempts, windows = validate_review(clip)
        if sha256(ROOT/clip["video"]) != clip["video_sha256"] or metadata["fps"] != clip["fps"]:
            raise ValueError("Video/review mismatch")
        rows = [json.loads(line) for line in detection_path.read_text().splitlines()]
        if len(rows) != clip["frames"] or len(rows) != metadata["frames_processed"]:
            raise ValueError("Frame count mismatch")
        run = {"clip": clip_name, "source": str(directory.relative_to(ROOT)),
               "input_sha256": {"detections": sha256(detection_path), "summary": sha256(summary_path), "review": sha256(review_path), "video": clip["video_sha256"]},
               "metadata": metadata, "variants": {}}
        diagonal, fps = math.hypot(metadata["width"], metadata["height"]), metadata["fps"]
        for variant in ("baseline", "candidate_before", "tracker_only", "shots_only", "candidate_after"):
            tracker = (BallTracker(.05*diagonal, math.floor(.2*fps), max(2, round(.5*fps)))
                       if variant == "baseline" else (before if variant in ("candidate_before", "shots_only") else CandidateTracker)(fps, diagonal))
            analyzer_class = shots_before if variant in ("baseline", "candidate_before", "tracker_only") else ShotAnalyzer
            tracks, states, events = replay(rows, metadata, tracker, analyzer_class(fps, .25, time_aware=variant != "baseline"))
            if variant == "baseline":
                current = replay(rows, metadata,
                    BallTracker(.05*diagonal, math.floor(.2*fps), max(2, round(.5*fps))), ShotAnalyzer(fps, .25))
                if current != (tracks, states, events):
                    raise ValueError("Shipped baseline changed")
                run["legacy_baseline_unchanged"] = True
            prefix = f"{len(report['runs'])}-{clip_name}-{variant}"
            outputs = {}
            for kind, values in (("tracks", tracks), ("states", states)):
                path = args.output/f"{prefix}-{kind}.jsonl"
                path.write_text("".join(json.dumps(v)+"\n" for v in values), encoding="utf-8")
                outputs[path.name] = sha256(path)
            run["variants"][variant] = {"settings": {"gap_seconds": .25, "time_aware": variant != "baseline", "tracker": variant},
                "events": events, "counts": {o: sum(e["outcome"] == o for e in events) for o in ("possible_make", "possible_miss", "unknown")},
                "comparison": compare_attempts(attempts, windows, events),
                "window_diagnostics": window_diagnostics(rows, tracks, windows), "outputs_sha256": outputs}
        report["runs"].append(run)
    (args.output/"report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps([{ "source": r["source"], "variants": {k: {"counts": v["counts"], "comparison": v["comparison"]} for k,v in r["variants"].items()}} for r in report["runs"]], indent=2))


if __name__ == "__main__":
    main()
