"""Scene cuts must not let unrelated frames supply a shot's outcome evidence."""
from pathlib import Path
import tempfile
import unittest

import av
import numpy as np

from cv.src.contract import Settings
from cv.src.pipeline import analyze_video
from cv.src.scenes import SceneDetector
from tests.fixtures import ScriptedDetector


class SceneTests(unittest.TestCase):
    def test_cut_breaks_otherwise_plausible_make_in_real_pipeline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            video, weights = root/'cut.mp4', root/'synthetic.bin'
            weights.write_bytes(b'test-only')
            with av.open(str(video), 'w') as output:
                stream = output.add_stream('mpeg4', rate=30)
                stream.width = stream.height = 200
                stream.pix_fmt = 'yuv420p'
                for i in range(36):
                    pixels = np.zeros((200, 200, 3), dtype=np.uint8)
                    pixels[:, :, 1 if i < 5 else 2] = 240
                    frame = av.VideoFrame.from_ndarray(pixels, format='bgr24')
                    for packet in stream.encode(frame):
                        output.mux(packet)
                for packet in stream.encode():
                    output.mux(packet)
            result = analyze_video(video, Settings(), root/'run', detector=ScriptedDetector(), weights=weights)
            self.assertFalse(any(e['outcome'] == 'made' for e in result['events']))
            self.assertEqual(result['scene_analysis']['scene_count'], 2)
            self.assertEqual(result['scene_analysis']['boundaries'][0]['first_changed_frame'], 5)
            self.assertEqual(result['events'][0]['outcome'], 'unknown')
            self.assertLess(result['events'][0]['end_seconds'], 5/30)
            self.assertTrue((root/'run/scenes.jsonl').is_file())

    def test_pan_preserving_colors_is_not_a_hard_cut(self):
        detector = SceneDetector()
        image = np.zeros((72, 128, 3), dtype=np.uint8)
        image[:, :64, 1] = 230
        image[:, 64:, 2] = 230
        self.assertFalse(detector.update(image)['boundary'])
        self.assertFalse(detector.update(np.roll(image, 32, axis=1))['boundary'])

    def test_small_motion_or_brightness_change_is_not_a_cut(self):
        detector = SceneDetector()
        image = np.full((72, 128, 3), 100, dtype=np.uint8)
        detector.update(image)
        image[5:10, 10:15] = 240
        self.assertFalse(detector.update(image)['boundary'])
        self.assertFalse(detector.update(np.clip(image.astype(int)+5, 0, 255).astype(np.uint8))['boundary'])

    def test_first_frame_is_not_a_boundary_and_large_cut_is(self):
        detector = SceneDetector()
        a = np.full((72, 128, 3), [0, 230, 0], dtype=np.uint8)
        b = np.full((72, 128, 3), [0, 0, 230], dtype=np.uint8)
        self.assertEqual(detector.update(a)['scene_id'], 0)
        self.assertTrue(detector.update(b)['transition'])
        cut = detector.update(b)
        self.assertTrue(cut['boundary'])
        self.assertEqual(cut['scene_id'], 1)
        self.assertFalse(detector.update(b)['boundary'])

    def test_one_frame_flash_is_withheld_but_does_not_split_scene(self):
        detector = SceneDetector()
        a = np.full((72, 128, 3), [0, 230, 0], dtype=np.uint8)
        b = np.full((72, 128, 3), [0, 0, 230], dtype=np.uint8)
        detector.update(a)
        self.assertTrue(detector.update(b)['transition'])
        resumed = detector.update(a)
        self.assertFalse(resumed['boundary'])
        self.assertFalse(resumed['transition'])
        self.assertEqual(resumed['scene_id'], 0)

