import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cv.src.contract import Settings
from cv.src.pipeline import analyze_video
from tests.fixtures import make_video, ScriptedDetector
from tools.replay_video import replay_video


class ReplayVideoTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.video = make_video(self.root/'source.mp4')
        self.weights = self.root/'synthetic.bin'
        self.weights.write_bytes(b'test-only')
        self.reference, self.output = self.root/'reference', self.root/'replay'
        analyze_video(self.video, Settings(), self.reference, detector=ScriptedDetector(), weights=self.weights)
        model = patch('tools.replay_video.DEFAULT_WEIGHTS', self.weights)
        model.start()
        self.addCleanup(model.stop)

    def test_saved_inference_replays_without_new_detector_and_is_explicit(self):
        with patch('cv.src.detector.Detector', side_effect=AssertionError('No new inference allowed')):
            evidence = replay_video(self.video, self.reference, self.output)
        self.assertEqual(evidence['before_summary'], evidence['after_summary'])
        self.assertIn('no new model run', evidence['scope'])
        self.assertTrue((self.root/'replay-replay.json').is_file())
        self.assertEqual(json.loads((self.output/'result.json').read_text())['timebase']['frames'], 36)

    def test_tampered_detection_log_is_rejected_before_creating_output(self):
        with (self.reference/'detections.jsonl').open('a') as f:
            f.write('{}\n')
        with self.assertRaisesRegex(ValueError, 'detection log hash'):
            replay_video(self.video, self.reference, self.output)
        self.assertFalse(self.output.exists())

    def test_tampered_result_and_existing_evidence_are_preserved(self):
        result_path = self.reference/'result.json'
        result_path.write_text(result_path.read_text()+' ')
        with self.assertRaisesRegex(ValueError, 'result hash'):
            replay_video(self.video, self.reference, self.output)
        marker = self.root/'replay-replay.json'
        marker.write_text('preserve')
        with self.assertRaises(FileExistsError):
            replay_video(self.video, self.reference, self.output)
        self.assertEqual(marker.read_text(), 'preserve')

    def test_source_edit_during_analysis_never_writes_complete_manifest(self):
        output = self.root/'source-changed-during-run'
        with patch('cv.src.pipeline.code_hash', side_effect=['a'*64, 'b'*64]):
            with self.assertRaisesRegex(ValueError, 'changed'):
                analyze_video(self.video, Settings(), output, detector=ScriptedDetector(), weights=self.weights)
        self.assertFalse((output/'manifest.json').exists())
        self.assertFalse((output/'result.json').exists())

