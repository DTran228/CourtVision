"""Source eligibility and honest clip-level error accounting; no fake inference."""
import json
from pathlib import Path
import tempfile
import unittest

from tools.game_baseline import LABELS, eligibility, errors, inventory, save, source_label


class GameBaselineTests(unittest.TestCase):
    def row(self):
        return {"source_file": "Basketball_51 dataset/ft0/ft0_v108_000001_x264.mp4",
                "source_class": "ft0", "publisher_label": LABELS["ft0"], "group_hint": "v108",
                "sha256": "a"*64, "decode": {"valid": True},
                "inspection": {"decision": "basketball_footage"}}

    def test_exact_source_class_not_filename_guess(self):
        self.assertEqual(source_label(self.row()["source_file"]), ("ft0", "v108"))
        for name in ("Basketball_51 dataset/other/ft0_v108_000001_x264.mp4",
                     "Basketball_51 dataset/ft1/ft0_v108_000001_x264.mp4",
                     "../ft0/ft0_v108_000001_x264.mp4"):
            with self.assertRaises(ValueError):
                source_label(name)

    def test_placeholder_pending_invalid_and_failed_remain_excluded(self):
        r = self.row()
        self.assertIsNone(eligibility(r, set()))
        for decision in ("pending", "placeholder", "uncertain"):
            r["inspection"]["decision"] = decision
            self.assertEqual(eligibility(r, set()), "uninspected_or_placeholder")
        r["decode"]["valid"] = False
        self.assertEqual(eligibility(r, set()), "invalid_decode")
        r["failure"] = "HTTP 403"
        self.assertEqual(eligibility(r, set()), "acquisition_or_decode_failure")

    def test_tampered_label_and_duplicate_not_eligible(self):
        r = self.row()
        self.assertEqual(eligibility(r, {r["sha256"]}), "duplicate_input_hash")
        r["publisher_label"] = "Free throw make"
        with self.assertRaises(ValueError):
            eligibility(r, set())

    def test_multiple_outputs_never_pick_favorable_candidate(self):
        r = errors("3p1", [{"outcome": o} for o in ("made", "unknown", "missed", "made")])
        self.assertEqual(r["candidate_count"], 4)
        self.assertTrue(r["multiple_candidates"])
        self.assertEqual(r["matching_outcome_candidates"], 2)
        self.assertEqual(r["opposite_outcome_candidates"], 1)
        self.assertEqual(r["unknown_candidates"], 1)
        self.assertTrue(errors("2p0", [])["no_candidate"])
        for cls, events in (("bogus", []), ("ft1", [{"outcome": "yes"}])):
            with self.assertRaises(ValueError):
                errors(cls, events)

    def test_missing_detection_distinct_from_unselected_detection(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            rows = [{"frame": 0, "detections": []},
                    {"frame": 1, "detections": [{"class": "basketball"}, {"class": "hoop"}]},
                    {"frame": 2, "detections": [{"class": "basketball"}]}]
            (p/"detections.jsonl").write_text("\n".join(map(json.dumps, rows)))
            (p/"tracks.jsonl").write_text("\n".join(json.dumps({"frame": i, "status": s})
                                                       for i, s in enumerate(("searching", "missing", "observed"))))
            result = inventory(p)
            self.assertEqual(result["ball_frames"], 2)
            self.assertEqual(result["ball_and_hoop_frames"], 1)
            self.assertEqual(result["ball_without_observed_track_frames"], [1])

    def test_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"manifest.json"
            save(p, {"original": True})
            with self.assertRaises(FileExistsError):
                save(p, {"original": False})
            self.assertEqual(json.loads(p.read_text()), {"original": True})


if __name__ == "__main__":
    unittest.main()
