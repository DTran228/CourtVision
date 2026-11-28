import copy
import unittest

from cv.src.dataset import score_clip, summarize, validate_dataset, track_selection_accuracy


def label():
    return {"schema_version": 1, "video_sha256": "a"*64, "recording_session_id": "synthetic-session",
            "split": "dev", "duration_seconds": 10, "reviewer": "synthetic test fixture",
            "review_status": "provisional", "fully_reviewed": True, "reviewed_intervals": [[0, 10]],
            "attempts": [{"id": "a", "contact_window": [2, 2.2], "outcome": "made", "visibility_tags": [], "occlusion_tags": []},
                         {"id": "b", "contact_window": [5, 5.2], "outcome": "missed", "visibility_tags": [], "occlusion_tags": []}]}


class DatasetTests(unittest.TestCase):
    def test_duplicate_miss_unknown_and_false_positive_have_correct_denominators(self):
        events = [{"id": str(i), "contact_seconds": t, "outcome": o}
                  for i, (t, o) in enumerate([(2.1, "unknown"), (2.1, "made"), (8, "missed")])]
        result = score_clip(label(), events)
        self.assertEqual((result["tp"], result["fp"], result["fn"]), (1, 2, 1))
        self.assertEqual(result["precision"], 1/3)
        self.assertEqual(result["recall"], 1/2)
        self.assertEqual(result["correct_over_all_labeled"], 0)
        self.assertEqual(result["confusion"]["made"]["unknown"], 1)
        self.assertEqual(result["unknown_rate"], 1/3)
        self.assertEqual(result["false_positives_per_minute"], 12)

    def test_session_split_leakage_rejected(self):
        a = label()
        b = {**copy.deepcopy(a), "video_sha256": "b"*64, "split": "test"}
        with self.assertRaisesRegex(ValueError, "leaks"):
            validate_dataset([a, b])

    def test_full_review_flag_must_be_a_boolean(self):
        for flag in ("false", "true", 0, 1, None, [], {}):
            with self.subTest(flag=flag):
                a = label()
                a["fully_reviewed"] = flag
                with self.assertRaisesRegex(ValueError, "boolean"):
                    validate_dataset([a])

    def test_partial_review_excludes_unreviewed_predictions(self):
        a = label()
        a.update(fully_reviewed=False, reviewed_intervals=[[1, 6]])
        r = score_clip(a, [{"id": "outside", "contact_seconds": 8, "outcome": "made"}])
        self.assertEqual(r["fp"], 0)
        self.assertEqual(r["fn"], 2)
        self.assertIsNone(r["false_positives_per_minute"])

    def test_negative_interval_and_fixed_tolerance(self):
        a = label()
        a["attempts"] = []
        self.assertEqual(score_clip(a, [{"id": "x", "contact_seconds": 3, "outcome": "made"}])["fp"], 1)
        e = [{"id": "x", "contact_seconds": 2.34, "outcome": "made"}]
        self.assertEqual(score_clip(label(), e)["tp"], 1)
        e[0]["contact_seconds"] = 2.36
        self.assertEqual(score_clip(label(), e)["tp"], 0)

    def test_frame_selection_includes_missing(self):
        rows = [{"video_sha256": "a"*64, "frame": i, "expected_detection_id": 1,
                 "selected_detection_id": selected} for i, selected in enumerate([1, None, 2])]
        self.assertEqual(track_selection_accuracy(rows)["accuracy"], 1/3)

    def test_resolved_precision_includes_duplicates_and_false_alarms(self):
        events = [{"id": str(i), "contact_seconds": t, "outcome": o}
                  for i, (t, o) in enumerate([(2.1, "made"), (2.1, "made"),
                                             (5.1, "unknown"), (8, "missed")])]
        result = score_clip(label(), events)
        self.assertEqual(result["recall"], 1)
        self.assertEqual(result["resolved_predictions"], 3)
        self.assertEqual(result["resolved_false_positives"], 2)
        self.assertEqual(result["verified_resolved_precision"], 1/3)
        self.assertEqual(result["resolved_attempt_coverage"], 1/2)
        self.assertEqual(result["prediction_resolution_rate"], 3/4)

    def test_abstaining_on_everything_never_passes_as_perfect(self):
        for events in ([], [{"id": "x", "contact_seconds": 2.1, "outcome": "unknown"}]):
            result = score_clip(label(), events)
            self.assertIsNone(result["verified_resolved_precision"])
            self.assertEqual(result["resolved_attempt_coverage"], 0)
            self.assertEqual(result["correct_over_all_labeled"], 0)

    def test_unknown_truth_cannot_verify_a_confident_decision(self):
        a = label()
        a["attempts"][0]["outcome"] = "unknown"
        result = score_clip(a, [{"id": "x", "contact_seconds": 2.1, "outcome": "made"}])
        self.assertEqual(result["unverifiable_resolved_predictions"], 1)
        self.assertEqual(result["verified_resolved_precision"], 0)
        self.assertEqual(result["resolved_false_positives"], 0)

    def test_summary_weights_decisions_and_keeps_review_gaps_visible(self):
        full = score_clip(label(), [{"id": "x", "contact_seconds": 2.1, "outcome": "made"}])
        partial_label = label()
        partial_label.update(fully_reviewed=False, reviewed_intervals=[[1, 6]])
        partial = score_clip(partial_label, [
            {"id": "x", "contact_seconds": 2.1, "outcome": "missed"},
            {"id": "y", "contact_seconds": 5.1, "outcome": "made"},
            {"id": "outside", "contact_seconds": 8, "outcome": "made"}])
        result = summarize([full, partial])
        self.assertEqual(result["verified_resolved_precision"], 1/3)
        self.assertEqual(result["resolved_attempt_coverage"], 3/4)
        self.assertEqual(result["reviewed_fraction"], .75)
        self.assertEqual(result["fully_reviewed_clips"], 1)
        self.assertEqual(partial["predictions_excluded"], 1)
        self.assertEqual(summarize([])["verified_resolved_precision"], None)

    def test_negative_video_confident_false_alarm_is_not_hidden(self):
        a = label()
        a["attempts"] = []
        result = score_clip(a, [{"id": "x", "contact_seconds": 3, "outcome": "made"}])
        self.assertEqual(result["verified_resolved_precision"], 0)
        self.assertEqual(result["resolved_false_positives"], 1)
        self.assertIsNone(result["resolved_attempt_coverage"])
