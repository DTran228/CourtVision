"""Independent read-only-source acceptance probe; no model inference."""
import hashlib
import json
from pathlib import Path
import zipfile
import av

from cv.src.contract import Settings, code_hash
from cv.src.pipeline import analyze_video

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
SUBMITTED = ROOT/'docs/evidence/auto-accuracy-2026-11-27'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

manifest = read(SUBMITTED/'bundle-manifest.json')
archive = OUT/'downloaded-evidence.zip'
assert digest(archive.read_bytes()) == manifest['archive_sha256']
assert archive.stat().st_size == manifest['archive_bytes']
with zipfile.ZipFile(archive) as bundle:
    for name, info in manifest['files'].items():
        content = bundle.read(name)
        assert len(content) == info['bytes'] and digest(content) == info['sha256'], name

old, new = read(SUBMITTED/'verified/report.json'), read(OUT/'replay/report.json')
assert old['code_sha256'] == new['code_sha256']
assert old['runs'] == new['runs']

files = ['cv/src/candidate_tracker.py', 'cv/src/shots.py', 'cv/src/pipeline.py',
         'backend/app/worker.py', 'cv/src/contract.py', 'cv/src/scenes.py']
before = {p: digest((ROOT/p).read_bytes()) for p in files}
fixture = read(ROOT/'cv/tests/fixtures/acquisition_miss.json')

class SavedDetector:
    def __init__(self):
        self.index = 0
    def detect(self, frame):
        row = fixture['rows'][self.index]
        self.index += 1
        return row['detections']

detector = SavedDetector()
pipeline_hash = code_hash()
# Original development media fails the product CFR admission rule. Preserve it
# and the rejected partial output; create a local 30fps derivative only to test
# artifact provenance, without claiming original-media pipeline acceptance.
derived = OUT/'threemiss-cfr-v2.mp4'
with av.open(str(ROOT/'cv/sample_videos/threemiss.mp4')) as source, av.open(str(derived), 'w') as dest:
    stream = dest.add_stream('mpeg4', rate=30)
    stream.width, stream.height = source.streams.video[0].width, source.streams.video[0].height
    stream.pix_fmt = 'yuv420p'
    for frame in source.decode(video=0):
        frame = av.VideoFrame.from_ndarray(frame.to_ndarray(format='bgr24'), format='bgr24')
        for packet in stream.encode(frame):
            dest.mux(packet)
    for packet in stream.encode():
        dest.mux(packet)
result = analyze_video(derived,
    Settings(tracker='candidate'), OUT/'pipeline-miss-cfr', detector=detector)
assert detector.index == len(fixture['rows'])
assert len(result['events']) == 1 and result['events'][0]['outcome'] == 'missed'
detections = [json.loads(s) for s in (OUT/'pipeline-miss-cfr/detections.jsonl').read_text().splitlines()]
tracks = [json.loads(s) for s in (OUT/'pipeline-miss-cfr/tracks.jsonl').read_text().splitlines()]
checked, unselected = [], []
for event in result['events']:
    for point in event['evidence']:
        frame = point['frame']
        assert point['reference'] == f'detections.jsonl#{frame}'
        row = detections[frame]
        balls = [d for d in row['detections'] if d['class'] == 'basketball']
        assert any([(d['bbox'][0]+d['bbox'][2])/2, (d['bbox'][1]+d['bbox'][3])/2] == point['ball_center']
                   and d.get('source', 'model') == point['source'] for d in balls)
        assert any(d['class'] == 'hoop' and d['bbox'] == point['hoop_bbox'] for d in row['detections'])
        assert abs(point['timestamp_seconds']-row['timestamp_seconds']) < 1e-6
        checked.append(frame)
        if tracks[frame]['status'] != 'observed':
            unselected.append(frame)
after = {p: digest((ROOT/p).read_bytes()) for p in files}
assert before == after and code_hash() == pipeline_hash
summary = {'archive_sha256': manifest['archive_sha256'], 'archive_members_verified': len(manifest['files']),
    'same_input_runs_exactly_equal': len(new['runs']), 'source_sha256': after,
    'pipeline_code_sha256': pipeline_hash, 'pipeline_summary': result['summary'],
    'evidence_frames_verified': checked, 'warmup_frames_without_selected_track': unselected,
    'scope': 'Saved detections injected into 30fps derivative; original media rejected as VFR/nonzero-start. Provenance test only, no detector inference or new accuracy labels.'}
(OUT/'verification.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print(json.dumps(summary, indent=2))
