"""Execute the saved real-video regression against preserved and current code."""
import argparse
import json
from pathlib import Path
import unittest

import cv.tests.test_acquisition_evidence as regression
from tools.accuracy_replay import load_class


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--snapshots", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    current = regression.CandidateTracker, regression.ShotAnalyzer
    old_tracker = load_class(args.snapshots/"candidate_before.py", "CandidateTracker")
    old_shots = load_class(args.snapshots/"shots_before.py", "ShotAnalyzer")
    records = []
    try:
        for variant, tracker, shots in [("before", old_tracker, old_shots),
                ("tracker_only", current[0], old_shots), ("shots_only", old_tracker, current[1]),
                ("after", *current)]:
            regression.CandidateTracker, regression.ShotAnalyzer = tracker, shots
            with (args.output/f"{variant}.log").open("x", encoding="utf-8") as log:
                suite = unittest.TestSuite([regression.AcquisitionEvidenceTests("test_saved_miss_preserves_observed_rim_crossing")])
                result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
            records.append({"variant": variant, "tests": result.testsRun,
                "failures": len(result.failures), "errors": len(result.errors), "successful": result.wasSuccessful()})
    finally:
        regression.CandidateTracker, regression.ShotAnalyzer = current
    (args.output/"results.json").write_text(json.dumps(records, indent=2), encoding="utf-8")
    print(json.dumps(records))
    if ([r["successful"] for r in records] != [False, False, False, True]
            or any(r["errors"] for r in records)):
        raise SystemExit("Expected assertion failure before and with either half alone, then success after")


if __name__ == "__main__":
    main()
