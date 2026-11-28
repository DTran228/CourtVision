"""A saved event reference must resolve to its claimed observed ball and hoop."""
import json
from pathlib import Path
import tempfile
import unittest

from cv.src.contract import Settings
from cv.src.pipeline import analyze_video
from tests.fixtures import make_video


class EvidenceLinkTests(unittest.TestCase):
    def test_acquisition_evidence_resolves_even_before_selected_track_existed(self):
        fixture = json.loads((Path(__file__).resolve().parents[1]/'cv/tests/fixtures/acquisition_miss.json').read_text())
        rows = fixture['rows']

        class SavedDetections:
            def __init__(self):
                self.index = 0

            def detect(self, frame):
                detections = rows[self.index]['detections']
                self.index += 1
                return detections

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # Encoded synthetic frames + original detection fixture: provenance
            # regression only, never an inference or basketball accuracy run.
            video = make_video(root/'synthetic.mp4', pts=list(range(len(rows))),
                               width=fixture['summary']['width'], height=fixture['summary']['height'])
            weights = root/'synthetic-weights'
            weights.write_bytes(b'test-only')
            output = root/'run'
            result = analyze_video(video, Settings(tracker='candidate'), output,
                                   detector=SavedDetections(), weights=weights)
            self.assertEqual([e['outcome'] for e in result['events']], ['missed'])
            artifact_rows = {name: [json.loads(line) for line in (output/name).read_text().splitlines()]
                             for name in ('tracks.jsonl', 'detections.jsonl')}
            for point in result['events'][0]['evidence']:
                name, frame = point['reference'].split('#')
                row = artifact_rows[name][int(frame)]
                self.assertEqual(row['frame'], point['frame'])
                self.assertEqual(row['timestamp_seconds'], point['timestamp_seconds'])
                if name == 'tracks.jsonl':
                    self.assertEqual(row['status'], 'observed', 'Reference must not claim a searching track is observed')
                    self.assertEqual(row['center'], point['ball_center'])
                else:
                    centers = [[(d['bbox'][0]+d['bbox'][2])/2, (d['bbox'][1]+d['bbox'][3])/2]
                               for d in row['detections'] if d['class'] == 'basketball']
                    self.assertIn(point['ball_center'], centers)
                    self.assertIn(point['hoop_bbox'], [d['bbox'] for d in row['detections'] if d['class'] == 'hoop'])
