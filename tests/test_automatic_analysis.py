"""Automatic output must not inherit reliability from processing or user edits."""
import unittest

from backend.app.analysis import automatic_analysis


class AutomaticAnalysisTests(unittest.TestCase):
    def result(self, outcomes):
        return {"events": [{"id": str(i), "outcome": outcome} for i, outcome in enumerate(outcomes)],
                "timebase": {"duration_seconds": 60}, "timings": {"pipeline_seconds": 12}}

    def test_resolved_events_are_not_evidence_of_whole_video_accuracy(self):
        report = automatic_analysis(self.result(["made", "missed"]))
        self.assertEqual(report["candidate_summary"]["makes"], 1)
        self.assertEqual(report["candidate_summary"]["misses"], 1)
        self.assertIsNone(report["candidate_summary"]["fg_percent"])
        self.assertIsNone(report["final_statistics"])
        self.assertEqual(report["status"], "not_qualified")
        self.assertFalse(report["requires_user_review"])

    def test_empty_detection_does_not_claim_no_shots(self):
        report = automatic_analysis(self.result([]))
        self.assertIsNone(report["final_statistics"])
        self.assertIn("no_candidates", report["reason_codes"])

    def test_unknown_is_preserved_and_not_a_miss(self):
        report = automatic_analysis(self.result(["made", "unknown"]))
        self.assertEqual(report["candidate_summary"]["unknown"], 1)
        self.assertEqual(report["candidate_summary"]["misses"], 0)
        self.assertIn("unresolved_outcomes", report["reason_codes"])

    def test_stored_summary_cannot_certify_automatic_results(self):
        result = self.result(["made"])
        result["summary"] = {"review_complete": True, "fg_percent": 100}
        result["qualification"] = {"status": "reliable"}
        report = automatic_analysis(result)
        self.assertIsNone(report["final_statistics"])
        self.assertIsNone(report["candidate_summary"]["fg_percent"])
        self.assertEqual(report["scope"], "uploaded_clip")

