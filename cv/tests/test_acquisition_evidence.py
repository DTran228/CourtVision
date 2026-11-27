"""Regressions for observed warm-up evidence, including one saved real failure."""
import json
import math
from pathlib import Path
import unittest

from cv.src.candidate_tracker import CandidateTracker
from cv.src.shots import ShotAnalyzer


class AcquisitionEvidenceTests(unittest.TestCase):
    def replay_fixture(self, offset=0):
        fixture = json.loads((Path(__file__).parent/"fixtures/acquisition_miss.json").read_text())
        media = fixture["summary"]
        tracker = CandidateTracker(media["fps"], math.hypot(media["width"], media["height"]))
        analyzer = ShotAnalyzer(media["fps"], .25, time_aware=True)
        events = []
        for row in fixture["rows"]:
            frame = row["frame"]
            track = tracker.update(row["detections"], frame/media["fps"], shot_active=analyzer.active is not None)
            _, event = analyzer.update(frame+offset, track, row["detections"])
            if event:
                events.append(event)
        return fixture, events

    def test_saved_miss_preserves_observed_rim_crossing(self):
        fixture, events = self.replay_fixture()
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual(event["outcome"], "possible_miss")
        self.assertEqual((event["outcome"], event["start_frame"], event["crossing_frame"], event["end_frame"]),
                         ("possible_miss", 135, 137, 140))
        # Every evidence position and hoop must exist in that original log row.
        for point in event["evidence"]:
            detections = fixture["rows"][point["frame"]]["detections"]
            centers = [[(d["bbox"][0]+d["bbox"][2])/2, (d["bbox"][1]+d["bbox"][3])/2]
                       for d in detections if d["class"] == "basketball"]
            self.assertIn(point["ball_center"], centers)
            self.assertIn(point["hoop_bbox"], [d["bbox"] for d in detections if d["class"] == "hoop"])
            self.assertEqual(point["source"], "color_motion")

    def test_recreated_tracker_uses_global_analyzer_frames(self):
        _, events = self.replay_fixture(offset=1000)
        self.assertEqual([(e["outcome"], e["start_frame"], e["crossing_frame"], e["end_frame"])
                          for e in events], [("possible_miss", 1135, 1137, 1140)])

    def test_observation_buffer_is_bounded_and_emitted_only_on_acquisition(self):
        tracker = CandidateTracker(30, 300)
        hoop = {"class": "hoop", "bbox": [80, 100, 120, 120], "confidence": .9}
        emissions = []
        for i in range(10):
            y = 50+4*i
            ball = {"class": "basketball", "bbox": [97, y-3, 103, y+3], "confidence": .8}
            track = tracker.update([hoop, ball], i/30)
            if "acquisition_observations" in track:
                emissions.append(track)
            for candidate in tracker.tracks.values():
                self.assertLessEqual(len(candidate["observations"]), 7)
        self.assertEqual(len(emissions), 1)
        self.assertEqual([p["frames_ago"] for p in emissions[0]["acquisition_observations"]], [2, 1])

    def test_warmup_cannot_cross_gap_identity_or_future_frame(self):
        for index, ident, status in [(0, 2, "observed"), (10, 1, "observed"), (0, 1, "missing"), (-1, 1, "observed")]:
            analyzer = ShotAnalyzer(30, .25, time_aware=True)
            track = {"track_id": 1, "status": "observed", "center": [100, 90],
                     "acquisition_observations": [{"frames_ago": 10-index,
                         "track": {"track_id": ident, "status": status, "center": [100, 70]}, "detections": []}]}
            with self.assertRaises(ValueError):
                analyzer.update(10, track, [])

    def test_legacy_mode_does_not_consume_warmup(self):
        analyzer = ShotAnalyzer(30, .25)
        track = {"track_id": 1, "status": "observed", "center": [100, 90],
                 "acquisition_observations": [{"frame": -1}]}
        self.assertEqual(analyzer.update(10, track, []), ("waiting", None))


if __name__ == "__main__":
    unittest.main()
