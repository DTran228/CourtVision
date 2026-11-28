"""Rerun tracking and scene handling on an unchanged video's saved detections.

No model inference or accuracy measurement takes place. Reuse is bound to the
original video hash, model, settings and each decoded presentation timestamp.
"""
import argparse
import json
from pathlib import Path

from cv.src.contract import Settings, sha256, validate_result
from cv.src.pipeline import DEFAULT_WEIGHTS, analyze_video, atomic_json


def replay_video(video, reference, output):
    video, reference, output = Path(video), Path(reference), Path(output)
    evidence_path = output.parent/(output.name+'-replay.json')
    if output.exists() or evidence_path.exists():
        raise FileExistsError('Choose a new output path; existing runs/evidence are preserved')
    previous = validate_result(json.loads((reference/'result.json').read_text()))
    if sha256(video) != previous['video_sha256'] or sha256(DEFAULT_WEIGHTS) != previous['model_sha256']:
        raise ValueError('Source video/model differs from saved run')
    if previous['settings'].get('recovery'):
        raise ValueError('Replay requires model-only detections; recovery would otherwise run twice')
    manifest = json.loads((reference/'manifest.json').read_text())
    if manifest.get('complete') is not True or manifest.get('run_id') != previous['run_id']:
        raise ValueError('Reference run is incomplete')
    if manifest['artifacts'].get('result.json') != sha256(reference/'result.json'):
        raise ValueError('Saved result hash differs from manifest')
    detection_path = reference/'detections.jsonl'
    if manifest['artifacts'].get('detections.jsonl') != sha256(detection_path):
        raise ValueError('Saved detection log hash differs from manifest')
    rows = [json.loads(line) for line in detection_path.read_text().splitlines()]
    if len(rows) != previous['timebase']['frames']:
        raise ValueError('Saved detection frame count differs')
    # CFR/zero-start were validated when the original upload was accepted.
    for i, row in enumerate(rows):
        if row['frame'] != i or abs(row['timestamp_seconds']-i/previous['timebase']['fps']) > .0011:
            raise ValueError('Saved detection timestamps are not aligned')

    class SavedDetector:
        def __init__(self):
            self.index = 0

        def detect(self, frame):
            row = rows[self.index]
            self.index += 1
            return row['detections']

    detector = SavedDetector()
    result = analyze_video(video, Settings(**previous['settings']), output, detector=detector, weights=DEFAULT_WEIGHTS)
    if detector.index != len(rows):
        raise ValueError('Saved detections not consumed exactly once')
    evidence = {
        'scope': 'Saved-inference replay only; no new model run, ground truth or accuracy claim',
        'reference_run_id': previous['run_id'], 'new_run_id': result['run_id'],
        'video_sha256': previous['video_sha256'], 'detections_sha256': sha256(detection_path),
        'reference_code_sha256': previous['code_sha256'], 'new_code_sha256': result['code_sha256'],
        'before_summary': previous['summary'], 'after_summary': result['summary'],
        'scene_analysis': result['scene_analysis'],
    }
    atomic_json(evidence_path, evidence)
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--video', type=Path, required=True)
    parser.add_argument('--reference-run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(replay_video(args.video, args.reference_run, args.output), indent=2))


if __name__ == '__main__':
    main()
