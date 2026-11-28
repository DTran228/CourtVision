from collections import Counter
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools.local_detector_pilot import (ARCHIVE_SHA, game_id, game_split, labels, prepare,
    two_class_labels, selected_rows, build_two_class, verify_two_class, digest, per_class_metrics, save)


class LocalDetectorPilotTests(unittest.TestCase):
    def test_game_partition_is_deterministic_disjoint_and_groups_frames(self):
        ids = [f'{i:010}' for i in range(60)]
        first = game_split(ids+ids)
        self.assertEqual(first, game_split(reversed(ids)))
        self.assertEqual(Counter(first.values()), {'train':42,'validation':9,'reserved_test':9})
        self.assertEqual(game_id('yolo/train/images/bkn-vs-det-0022400861_000013.jpg'), '0022400861')
        with self.assertRaises(ValueError):
            game_id('clip-v108.jpg')

    def test_invalid_box_or_class_cannot_silently_enter_training(self):
        self.assertEqual(labels('0 .5 .5 .1 .2')[0][0],0)
        for text in ('4 .5 .5 .1 .2','0 nan .5 .1 .2','0 .5 .5 0 .2','0 .5 .5 2 .2','0 .5 .5'):
            with self.assertRaises(ValueError):
                labels(text)

    def test_archive_path_escape_rejected_before_any_extraction(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            archive = root/'unsafe.zip'
            with ZipFile(archive,'w') as z:
                z.writestr('../escape.txt','not source data')
            with patch('tools.local_detector_pilot.digest',return_value=ARCHIVE_SHA):
                with self.assertRaisesRegex(ValueError,'Unsafe'):
                    prepare(archive,root/'output')
            self.assertFalse((root/'output').exists())
            self.assertFalse((root/'escape.txt').exists())

    def test_existing_preparation_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)/'existing'
            output.mkdir()
            marker = output/'owner-file'
            marker.write_text('preserve')
            with self.assertRaises(FileExistsError):
                prepare(Path(folder)/'unused.zip',output)
            self.assertEqual(marker.read_text(),'preserve')


class TwoClassExperimentTests(unittest.TestCase):
    def fixture(self, root):
        groups = game_split(f'{i:010}' for i in range(60))
        rows, selected = [], {'train':[], 'validation':[]}
        texts = [('train','0 .5 .5 .1 .2\n1 .4 .3 .2 .1\n2 .1 .1 .1 .1\n'),
                 ('train','2 .5 .5 .2 .2\n3 .1 .1 .1 .1\n'),
                 ('validation','1 .5 .5 .2 .2\n')]
        for i,(split,text) in enumerate(texts):
            game = next(g for g,s in groups.items() if s == split)
            name = f'game-{game}_{i:06}.jpg'
            image = root/'yolo/train/images'/name
            label = root/'yolo/train/labels'/Path(name).with_suffix('.txt')
            derivative = root/'pilot'/split/'images'/name
            derivative_label = root/'pilot'/split/'labels'/Path(name).with_suffix('.txt')
            for path,raw in ((image,b'source'),(derivative,b'derivative'),
                             (label,text.encode()),(derivative_label,text.encode())):
                path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(raw)
            relative = image.relative_to(root).as_posix()
            rows.append({'source_image':relative,'source_label':label.relative_to(root).as_posix(),
                         'publisher_game_id':game,'new_split':split,'eligible_for_pilot':True,
                         'image_sha256':digest(image),'label_sha256':digest(label),
                         'pilot_derivative_sha256':digest(derivative)})
            selected[split].append(relative)
        manifest = {'groups':groups,'images':rows,'pilot_images':selected,'reserved_test_used':False}
        (root/'manifest.json').write_text(json.dumps(manifest))
        return manifest

    def test_remapping_preserves_ball_hoop_coordinates_and_negative_frames(self):
        self.assertEqual(two_class_labels('0 .5 .4 .1 .2\n1 .1 .2 .3 .4\n2 .5 .5 .1 .1'),
                         '0 0.5 0.4 0.1 0.2\n1 0.1 0.2 0.3 0.4\n')
        self.assertEqual(two_class_labels('2 .5 .5 .1 .1\n3 .5 .5 .1 .1'), '')
        self.assertEqual(two_class_labels(''), '')
        with self.assertRaises(ValueError):
            two_class_labels('0 .5 .5 nan .1')

    def test_train_validation_and_reserved_game_injection_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); m=self.fixture(root)
            for split in ('validation','reserved_test'):
                broken=json.loads(json.dumps(m))
                row=broken['images'][0]
                row['new_split']=split
                row['publisher_game_id']=next(g for g,s in m['groups'].items() if s==split)
                with self.assertRaisesRegex(ValueError,'split isolation'):
                    selected_rows(broken)
            m['pilot_images']['validation'].append(m['pilot_images']['train'][0])
            with self.assertRaisesRegex(ValueError,'split isolation'):
                selected_rows(m)

    def test_hashes_negatives_and_data_tampering(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); prepared=root/'source'; prepared.mkdir(); self.fixture(prepared)
            with patch('tools.local_detector_pilot.FROZEN_MANIFEST_SHA',digest(prepared/'manifest.json')):
                output=root/'two'; build_two_class(prepared,output)
                expected=digest(output/'manifest.json'); m=verify_two_class(output,expected)
                self.assertEqual(m['counts']['train']['negatives'],1)
                negative=next(r for r in m['images'] if (output/r['label']).read_text()=='')
                self.assertTrue((output/negative['image']).exists())
                for relative in (negative['image'],negative['label'],'two.yaml','manifest.json'):
                    path=output/relative; original=path.read_bytes(); path.write_bytes(original+b'changed')
                    with self.assertRaises(ValueError): verify_two_class(output,expected)
                    path.write_bytes(original)
                extra=output/'train/images/extra.jpg'; extra.write_bytes(b'extra')
                with self.assertRaisesRegex(ValueError,'Unexpected'): verify_two_class(output,expected)
                extra.unlink()
                source_label=prepared/m['images'][0]['source_label']; source_label.write_text('changed')
                with self.assertRaisesRegex(ValueError,'changed'): build_two_class(prepared,root/'refused')
                self.assertFalse((root/'refused').exists())

    def test_frozen_manifest_tamper_is_refused_before_data_read(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); (root/'manifest.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'manifest changed'):
                build_two_class(root,root/'output')
            self.assertFalse((root/'output').exists())


class MetricArtifactTests(unittest.TestCase):
    def test_library_numpy_counts_and_scores_round_trip_as_json(self):
        import numpy as np
        class Metrics:
            def summary(self, decimals):
                return [{'Class':'basketball','Images':np.int64(25),'Instances':np.int64(25),
                         'Box-P':np.float32(.5),'mAP50':np.float64(.25)}]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'metrics.json'
            save(path,per_class_metrics(Metrics()))
            row=json.loads(path.read_text())[0]
            self.assertEqual(row['Images'],25)
            self.assertEqual(row['Box-P'],.5)
            self.assertEqual(row['mAP50'],.25)

    def test_failed_serialization_does_not_leave_partial_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'bad.json'
            with self.assertRaises(TypeError): save(path,{'bad':object()})
            self.assertFalse(path.exists())
