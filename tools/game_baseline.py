"""Bounded Basketball-51 development baseline; never a full-video accuracy score.

acquire RAW_DIR reads saved public metadata pages and downloads 12 clips.
run MANIFEST OUTPUT requires an agent-inspected media decision for every clip.
All destinations must be new. No production jobs or alternate detectors are used.
"""
import argparse
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import json
from pathlib import Path
import re
import sys
import traceback
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
LABELS = {
    "2p0": "Two point miss", "2p1": "Two point make",
    "3p0": "Three point miss", "3p1": "Three point make",
    "ft0": "Free throw miss", "ft1": "Free throw make",
}
BASE = "https://www.kaggle.com/api/v1/datasets/"
REF = "sarbagyashakya/basketball-51-dataset"
RAW_CAP = 100 * 1024**2


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024**2), b""):
            h.update(block)
    return h.hexdigest()


def save(path, value):
    with Path(path).open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2, allow_nan=False)


def source_label(name):
    parts = name.split("/")
    if len(parts) != 3 or parts[0] != "Basketball_51 dataset" or parts[1] not in LABELS:
        raise ValueError("Unsupported publisher path/class")
    cls = parts[1]
    match = re.fullmatch(rf"{cls}_(v\d+)_\d+_x264\.mp4", parts[2])
    if not match:
        raise ValueError("Unexpected filename; refusing inferred label/group")
    return cls, match[1]


def eligibility(row, seen):
    """Keep excluded/download-failed/duplicate clips in the attempted denominator."""
    if row.get("failure"):
        return "acquisition_or_decode_failure"
    cls, hint = source_label(row["source_file"])
    if row.get("source_class") != cls or row.get("group_hint") != hint:
        raise ValueError("Source label/group mismatch")
    if row.get("publisher_label") != LABELS[cls]:
        raise ValueError("Publisher label mismatch")
    if not row.get("decode", {}).get("valid"):
        return "invalid_decode"
    if row.get("inspection", {}).get("decision") != "basketball_footage":
        return "uninspected_or_placeholder"
    if row.get("sha256") in seen:
        return "duplicate_input_hash"
    return None


def errors(cls, events):
    if cls not in LABELS:
        raise ValueError("Unknown source class")
    outcomes = [e["outcome"] for e in events]
    if any(o not in {"made", "missed", "unknown"} for o in outcomes):
        raise ValueError("Invalid detector outcome")
    expected = "made" if cls.endswith("1") else "missed"
    return {"source_expected_outcome": expected, "candidate_count": len(events),
            "no_candidate": not events, "multiple_candidates": len(events) > 1,
            "unknown_candidates": outcomes.count("unknown"),
            "opposite_outcome_candidates": outcomes.count("missed" if expected == "made" else "made"),
            "matching_outcome_candidates": outcomes.count(expected),
            "all_outcomes": outcomes,
            "semantics": "Clip-class consistency only; no temporal matching, duplicate adjudication or whole-video recall."}


def acquire(dest, metadata_dir):
    dest.mkdir(parents=True, exist_ok=False)
    metadata = json.loads((metadata_dir / "basketball51-metadata.json").read_text(encoding="utf-8"))
    if metadata["currentVersionNumber"] != 1 or metadata["licenseName"] != "Apache 2.0":
        raise ValueError("Publisher version/license changed; inspect before continuing")
    files = {}
    pages = sorted(metadata_dir.glob("basketball51-page-*.json"))
    pages += [metadata_dir / "basketball51-page200.json"]
    for page in pages:
        for row in json.loads(page.read_text(encoding="utf-8"))["datasetFiles"]:
            files[row["name"]] = row
    selected = []
    for cls in LABELS:
        hints = set()
        for name, row in sorted(files.items()):
            try:
                label, hint = source_label(name)
            except ValueError:
                continue
            if label == cls and hint not in hints and 0 < row["totalBytes"] <= 5*1024**2:
                selected.append(row)
                hints.add(hint)
                if len(hints) == 2:
                    break
        if len(hints) != 2:
            raise ValueError(f"Insufficient metadata for two hints in {cls}")
    if sum(r["totalBytes"] for r in selected) > RAW_CAP:
        raise ValueError("Advertised media exceeds cap")
    manifest = {"source": REF, "version": 1, "publisher_license": "Apache 2.0",
                "metadata_sha256": digest(metadata_dir / "basketball51-metadata.json"),
                "metadata_pages": {p.name: digest(p) for p in pages},
                "grouping": "Filename vNNN hints only, provisional; no confirmed game/session IDs or held-out split.",
                "labels": "Exact publisher class names; clip-level only, not human-reviewed contact-window truth.",
                "selection": "Lexical first <=5MiB file per distinct hint, two hints per class; development sample.",
                "prior_exclusion": "NSVA HTTP200 VIDEO NOT AVAILABLE placeholder is excluded, not an acquired Basketball-51 clip.",
                "clips": []}
    spent = 0
    import av
    import cv2
    import numpy as np
    for item in selected:
        name = item["name"]
        cls, hint = source_label(name)
        path = dest / Path(name).name
        url = BASE + "download/" + REF + "/" + quote(name, safe="") + "?datasetVersionNumber=1"
        row = {"source_file": name, "source_class": cls, "publisher_label": LABELS[cls],
               "group_hint": hint, "group_status": "provisional_filename_hint", "url": url,
               "path": str(path.resolve()), "advertised_bytes": item["totalBytes"],
               "inspection": {"decision": "pending", "note": "Agent must inspect sheet before inference."}}
        manifest["clips"].append(row)
        try:
            with urlopen(url, timeout=45) as response, path.open("xb") as f:
                row["http_status"] = response.status
                row["content_type"] = response.headers.get("Content-Type")
                while block := response.read(min(65536, RAW_CAP-spent+1)):
                    spent += len(block)
                    if spent > RAW_CAP:
                        raise ValueError("Raw media transfer cap exceeded")
                    f.write(block)
            row.update(bytes=path.stat().st_size, sha256=digest(path))
            if row["bytes"] != row["advertised_bytes"]:
                raise ValueError("Downloaded size differs from publisher metadata")
            with av.open(str(path)) as c:
                frames = [f.to_ndarray(format="bgr24") for f in c.decode(video=0)]
            if not frames:
                raise ValueError("No decoded frames")
            row["decode"] = {"valid": True, "frames": len(frames), "width": frames[0].shape[1], "height": frames[0].shape[0]}
            indices = sorted(set(round(i*(len(frames)-1)/11) for i in range(12)))
            tiles = []
            for index in indices:
                tile = cv2.resize(frames[index], (320, 240))
                cv2.putText(tile, f"{index}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (0,255,255), 1)
                tiles.append(tile)
            sheet = np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,12,4)])
            sheet_path = dest / (path.stem + "-inspection.jpg")
            if not cv2.imwrite(str(sheet_path), sheet):
                raise ValueError("Cannot save contact sheet")
            row["inspection"]["sheet"] = str(sheet_path.resolve())
            row["inspection"]["sampled_frames"] = indices
        except Exception as exc:
            row["failure"] = f"{type(exc).__name__}: {exc}"
        print(name, row.get("failure", "decoded; inspection pending"), flush=True)
        if spent > RAW_CAP:
            break
    manifest["raw_transfer_bytes"] = spent
    save(dest / "manifest.json", manifest)


def inventory(output):
    detections = [json.loads(l) for l in (output / "detections.jsonl").read_text().splitlines()]
    tracks = [json.loads(l) for l in (output / "tracks.jsonl").read_text().splitlines()]
    ball = {r["frame"] for r in detections if any(d["class"] == "basketball" for d in r["detections"])}
    hoop = {r["frame"] for r in detections if any(d["class"] == "hoop" for d in r["detections"])}
    observed = {r["frame"] for r in tracks if r["status"] == "observed"}
    return {"frames": len(detections), "ball_frames": len(ball), "hoop_frames": len(hoop),
            "ball_and_hoop_frames": len(ball & hoop), "observed_track_frames": len(observed),
            "ball_without_observed_track_frames": sorted(ball-observed),
            "interpretation": "Raw availability vs selected track; unselected detections may be false positives or acquisition warmup, not proven tracker failure."}


def run(manifest_path, output):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=False)
    from cv.src.contract import Settings, MODEL_SHA256, code_hash
    from cv.src.pipeline import analyze_video, DEFAULT_WEIGHTS
    settings = Settings()
    if digest(DEFAULT_WEIGHTS) != MODEL_SHA256:
        raise ValueError("Pinned model mismatch")
    report = {"manifest_sha256": digest(manifest_path), "settings": settings.to_dict(),
              "config_sha256": settings.hash, "model_sha256": MODEL_SHA256,
              "code_sha256": code_hash(), "utility_sha256": digest(__file__),
              "source_manifest": manifest, "clips": []}
    seen = set()
    for index, row in enumerate(manifest["clips"]):
        record = {"index": index, "source_file": row["source_file"]}
        report["clips"].append(record)
        try:
            reason = eligibility(row, seen)
            if reason:
                record.update(status="excluded", reason=reason)
                continue
            path = Path(row["path"])
            if digest(path) != row["sha256"]:
                raise ValueError("Input hash changed")
            seen.add(row["sha256"])
            target = output / f"{index:02d}-{path.stem}"
            print("INFERENCE", row["source_file"], flush=True)
            with (output / f"{index:02d}-console.log").open("x") as log, redirect_stdout(log), redirect_stderr(log):
                result = analyze_video(path, settings, target)
            if result["code_sha256"] != report["code_sha256"]:
                raise ValueError("Pipeline changed between samples")
            record.update(status="complete", result=str(target / "result.json"),
                          errors=errors(row["source_class"], result["events"]),
                          availability=inventory(target), summary=result["summary"])
        except Exception as exc:
            record.update(status="failed", reason=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())
        finally:
            # Snapshot survives interruption; final report is created only at completion.
            (output / "progress.json").write_text(json.dumps(report, indent=2))
    report["denominator"] = {"attempted": len(manifest["clips"]),
                             **{s: sum(r["status"] == s for r in report["clips"]) for s in ("complete", "excluded", "failed")}}
    save(output / "report.json", report)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    a = sub.add_parser("acquire")
    a.add_argument("dest", type=Path)
    a.add_argument("--metadata-dir", type=Path, default=ROOT / "data/auto-analysis-research")
    r = sub.add_parser("run")
    r.add_argument("manifest", type=Path)
    r.add_argument("output", type=Path)
    args = p.parse_args()
    if args.command == "acquire":
        acquire(args.dest, args.metadata_dir)
    else:
        run(args.manifest, args.output)


if __name__ == "__main__":
    main()
