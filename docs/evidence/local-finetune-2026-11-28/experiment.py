"""One fixed local experiment for COU-16. No production imports or writes."""
import hashlib
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import time
from collections import Counter

ROOT = Path('C:/dev/CourtVision')
WORK = ROOT/'data/local-finetune-2026-11-28'
EVID = ROOT/'docs/evidence/local-finetune-2026-11-28'
SOURCE = ROOT/'data/local-training-2026-11-27/prepared-v2'
DATA = WORK/'original'
MODEL = ROOT/'cv/models/ebard-yolov8n.pt'
HEAD = 'fd61bf57626e67e6cac0daa9e8a96b577d150910'
SHIPPED = 'dfe3534d51bb21024d1a400c37f0c1fbf0c8b96ea9a56a5f3cb5454813bfd641'
FROZEN = 'bf2b0a43fae7a0226c0ae58ce982241af12e650364221bc80d81d3abc3087fe4'
NAMES = ['basketball', 'hoop', 'player', 'referee']

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(4*1024**2), b''):
            h.update(block)
    return h.hexdigest()

def save(path, obj):
    text = json.dumps(obj, indent=2, allow_nan=False)
    with Path(path).open('x', encoding='utf-8') as f:
        f.write(text+'\n')

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def git(*args):
    return subprocess.check_output(['git', '-c', 'safe.directory=C:/dev/CourtVision', *args], cwd=ROOT, text=True).strip()

def fingerprint():
    paths = git('ls-files', '--cached', '--others', '--exclude-standard').splitlines()
    paths += ['cv/models/ebard-yolov8n.pt', 'cv/models/yolo11s.pt',
              'data/local-training-2026-11-27/prepared-v2/manifest.json']
    return {p:sha(ROOT/p) for p in sorted(set(paths)) if (ROOT/p).is_file()
            and not p.startswith('docs/evidence/local-finetune-2026-11-28/')}

def prepare():
    import cv2
    import yaml
    assert Path.cwd().resolve() == ROOT and git('rev-parse', 'HEAD') == HEAD
    assert sha(MODEL) == SHIPPED and sha(SOURCE/'manifest.json') == FROZEN
    save(EVID/'before.json', {'cwd':str(Path.cwd()), 'head':HEAD,
         'status':git('status','--short'), 'files':fingerprint()})
    manifest = read(SOURCE/'manifest.json')
    groups = sorted(manifest['groups'])
    assert len(groups) == 60 and not manifest['reserved_test_used']
    random.Random(20261127).shuffle(groups)
    assert manifest['groups'] == {g:('train' if i<42 else 'validation' if i<51 else 'reserved_test') for i,g in enumerate(groups)}
    by_name = {r['source_image']:r for r in manifest['images']}
    assert len(by_name) == len(manifest['images'])
    rows, seen, counts = [], set(), {}
    for split,n in [('train',64),('validation',32)]:
        selection = manifest['pilot_images'][split]
        assert len(selection) == n
        counts[split] = Counter(images=0)
        for name in selection:
            row = by_name[name]
            game = re.search(r'-(\d{10})_\d+\.jpg$', Path(name).name)[1]
            assert name not in seen and row['eligible_for_pilot']
            assert row['new_split'] == manifest['groups'][game] == split
            assert game == row['publisher_game_id']
            seen.add(name)
            for key,hash_key,kind in [('source_image','image_sha256','images'), ('source_label','label_sha256','labels')]:
                source = (SOURCE/row[key]).resolve()
                assert SOURCE.resolve() in source.parents and sha(source) == row[hash_key]
                target = DATA/split/kind/source.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open('xb') as f:
                    f.write(source.read_bytes())
                assert sha(target) == row[hash_key]
            image = cv2.imread(str(DATA/split/'images'/Path(name).name))
            assert image is not None and min(image.shape[:2]) > 240
            counts[split]['images'] += 1
            for line in (SOURCE/row['source_label']).read_text(encoding='utf-8-sig').splitlines():
                if line.strip():
                    fields = line.split()
                    assert len(fields) == 5 and int(fields[0]) in range(4)
                    assert all(0<=float(v)<=1 for v in fields[1:])
                    assert min(map(float,fields[3:])) > 0
                    counts[split][NAMES[int(fields[0])]] += 1
            rows.append({**row,'original_shape':list(image.shape),
                'image':f'{split}/images/{Path(name).name}',
                'label':f'{split}/labels/{Path(row["source_label"]).name}'})
    (DATA/'data.yaml').write_text(yaml.safe_dump({'path':str(DATA),'train':'train/images',
        'val':'validation/images','names':NAMES},sort_keys=False),encoding='utf-8')
    save(DATA/'manifest.json', {'images':rows,'counts':counts,'groups':manifest['groups'],
        'frozen_manifest_sha256':FROZEN,'yaml_sha256':sha(DATA/'data.yaml'),'reserved_test_used':False})
    args = dict(data=str(DATA/'data.yaml'),epochs=3,imgsz=704,batch=2,nbs=2,workers=0,
        device='cpu',amp=False,seed=20261127,deterministic=True,cache=False,plots=False,
        freeze=10,warmup_epochs=0,optimizer='AdamW',lr0=.0001,lrf=1.0,weight_decay=.0005,
        mosaic=0,close_mosaic=0,mixup=0,cutmix=0,copy_paste=0,hsv_h=0,hsv_s=0,hsv_v=0,
        degrees=0,translate=0,scale=0,shear=0,perspective=0,flipud=0,fliplr=0,
        bgr=0,multi_scale=0,rect=False,save=True,val=True,cls_remap=False,
        project=str(WORK),name='training',exist_ok=False)
    save(EVID/'recipe.json', {'arguments':args,'script_sha256':sha(__file__),
        'initial_sha256':SHIPPED,'manifest_sha256':sha(DATA/'manifest.json'),
        'frozen_manifest_sha256':FROZEN,'cpu_threads':4,'training_subprocess_cap_seconds':300,
        'initialization':'All four shipped class channels retained, exact head tensors verified before optimization',
        'validation':dict(imgsz=704,batch=2,rect=False,conf=.001,iou=.7,max_det=300,classes=[0,1]),
        'planned_optimizer_steps':96,'lr_schedule':'constant 0.0001, no warmup',
        'reserved_test_used':False,'promotion':False,'sweep':False})
    (EVID/'experiment.py').write_bytes(Path(__file__).read_bytes())
    verify()
    print(json.dumps({'recipe_sha256':sha(EVID/'recipe.json'),'script_sha256':sha(__file__),'counts':counts}))

def verify():
    recipe = read(EVID/'recipe.json')
    assert sha(__file__) == recipe['script_sha256']
    assert sha(MODEL) == SHIPPED and sha(SOURCE/'manifest.json') == FROZEN
    assert sha(DATA/'manifest.json') == recipe['manifest_sha256']
    m = read(DATA/'manifest.json')
    assert sha(DATA/'data.yaml') == m['yaml_sha256']
    for row in m['images']:
        assert row['new_split'] in ('train','validation')
        assert m['groups'][row['publisher_game_id']] == row['new_split']
        for key,source_key,hash_key in [('image','source_image','image_sha256'),('label','source_label','label_sha256')]:
            assert sha(DATA/row[key]) == sha(SOURCE/row[source_key]) == row[hash_key]
    for split in ('train','validation'):
        for kind,key in [('images','image'),('labels','label')]:
            assert {p.relative_to(DATA).as_posix() for p in (DATA/split/kind).iterdir()} == {r[key] for r in m['images'] if r['new_split']==split}
    return recipe

def runtime():
    os.environ.update(YOLO_CONFIG_DIR=str(WORK/'runtime'),YOLO_OFFLINE='true',
        YOLO_AUTOINSTALL='false',WANDB_MODE='disabled',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4')
    import torch
    from ultralytics import settings
    torch.set_num_threads(4)
    settings.update({k:False for k in ('sync','clearml','comet','dvc','mlflow','raytune','tensorboard','wandb')})
    settings.update({'datasets_dir':str(DATA),'runs_dir':str(WORK),'weights_dir':str(WORK)})
    return torch

def evaluate(name, weights):
    recipe = verify()
    torch = runtime()
    from ultralytics import YOLO
    from ultralytics.models.yolo.detect.val import DetectionValidator
    batches = []
    class Audit(DetectionValidator):
        def preprocess(self, batch):
            batch = super().preprocess(batch)
            keep = (batch['cls'].view(-1)==0) | (batch['cls'].view(-1)==1)
            for key in ('cls','bboxes','batch_idx'):
                batch[key] = batch[key][keep]
            assert torch.isfinite(batch['img']).all()
            batches.append({'files':[Path(p).name for p in batch['im_file']],
                'shape':list(batch['img'].shape),'dtype':str(batch['img'].dtype),
                'tensor_sha256':hashlib.sha256(batch['img'].cpu().numpy().tobytes()).hexdigest()})
            return batch
        def postprocess(self, predictions):
            outputs = super().postprocess(predictions)
            return [{k:v[(row['cls']==0)|(row['cls']==1)] for k,v in row.items()} for row in outputs]
    model = YOLO(str(weights))
    assert list(model.names.values()) == NAMES and model.model.model[-1].nc == 4
    model.add_callback('on_val_start',lambda _:torch.set_num_threads(4))
    metrics = model.val(validator=Audit,data=str(DATA/'data.yaml'),device='cpu',workers=0,
        plots=False,save=False,save_json=False,half=False,augment=False,project=str(EVID),
        name=name+'-validation',exist_ok=False,**recipe['validation'])
    rows = [{k:(int(v) if k in ('Images','Instances') else str(v) if k=='Class' else float(v))
        for k,v in r.items()} for r in metrics.summary(decimals=9)]
    assert {r['Class'] for r in rows} == {'basketball','hoop'}
    expected = sorted(Path(r['image']).name for r in read(DATA/'manifest.json')['images'] if r['new_split']=='validation')
    assert sorted(f for b in batches for f in b['files']) == expected
    result = {'weights_sha256':sha(weights),'per_class':rows,'batches':batches,
        'recipe_sha256':sha(EVID/'recipe.json'),'threads':torch.get_num_threads()}
    if name == 'candidate':
        assert batches == read(EVID/'shipped.json')['batches']
        result['identical_model_inputs'] = True
    save(EVID/(name+'.json'),result)
    verify()

def fit():
    recipe = verify()
    assert not (WORK/'training').exists()
    torch = runtime()
    from ultralytics import YOLO
    model = YOLO(str(MODEL))
    expected_head = {k:v.clone() for k,v in model.model.model[-1].state_dict().items()}
    observed = {'optimizer_steps':0,'epoch_losses':[],'learning_rates':[]}
    before = {}
    def start(t):
        torch.set_num_threads(4)
        assert t.model.model[-1].nc == 4 and list(t.model.names.values()) == NAMES
        assert t.accumulate == 1
        assert all(torch.equal(v,expected_head[k]) for k,v in t.model.model[-1].state_dict().items())
        assert all(not v.requires_grad for k,v in t.model.named_parameters() if int(k.split('.')[1])<10)
        before.update({k:v.detach().clone() for k,v in t.model.named_parameters() if v.requires_grad})
        def step(*_):
            observed['optimizer_steps'] += 1
            assert all(torch.isfinite(v).all() for v in t.model.parameters())
        t.optimizer.register_step_post_hook(step)
        observed.update(head_nc=4,exact_shipped_head=True,accumulate=int(t.accumulate),threads=torch.get_num_threads())
    def epoch(t):
        assert torch.isfinite(t.tloss).all()
        observed['epoch_losses'].append([float(v) for v in t.tloss])
        observed['learning_rates'].append([float(g['lr']) for g in t.optimizer.param_groups])
    def end(t):
        observed['changed_trainable_tensors'] = sum(not torch.equal(before[k],v.detach()) for k,v in t.model.named_parameters() if k in before)
    model.add_callback('on_pretrain_routine_start',lambda _:torch.set_num_threads(4))
    model.add_callback('on_train_start',start)
    model.add_callback('on_train_epoch_end',epoch)
    model.add_callback('on_train_end',end)
    model.add_callback('on_val_start',lambda _:torch.set_num_threads(4))
    started = time.perf_counter()
    model.train(**recipe['arguments'])
    assert observed['optimizer_steps'] == 96 and observed['changed_trainable_tensors'] > 0
    assert len(observed['epoch_losses']) == 3
    checkpoint = WORK/'training/weights/best.pt'
    loaded = YOLO(str(checkpoint))
    assert all(torch.isfinite(v).all() for v in loaded.model.state_dict().values())
    verify()
    save(EVID/'training-result.json',{**observed,'elapsed_seconds':time.perf_counter()-started,
        'checkpoint_sha256':sha(checkpoint),'recipe_sha256':sha(EVID/'recipe.json'),
        'metrics':{k:float(v) for k,v in model.metrics.results_dict.items()},'finite_checkpoint':True})

def run():
    recipe = verify()
    evaluate('shipped',MODEL)
    assert not (WORK/'training').exists()
    started = time.perf_counter()
    with (EVID/'training-console.log').open('x',encoding='utf-8') as log:
        try:
            result = subprocess.run([sys.executable,str(Path(__file__).resolve()),'_fit'],
                stdout=log,stderr=subprocess.STDOUT,timeout=300,check=True)
        except (subprocess.TimeoutExpired,subprocess.CalledProcessError) as error:
            save(EVID/'failure.json',{'error':str(error),'elapsed_seconds':time.perf_counter()-started,
                'training_cap_seconds':300,'automatic_retry':False,'candidate_qualified':False})
            raise
    save(EVID/'subprocess.json',{'exit_code':result.returncode,'elapsed_seconds':time.perf_counter()-started,
        'training_cap_seconds':recipe['training_subprocess_cap_seconds'],'training_runs':1})
    evaluate('candidate',WORK/'training/weights/best.pt')

if __name__ == '__main__':
    {'prepare':prepare,'run':run,'_fit':fit}[sys.argv[1]]()
