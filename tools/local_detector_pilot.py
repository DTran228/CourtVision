"""Local-only, bounded detector-training research. Never changes shipped weights.

Publisher object boxes are not shot-outcome ground truth. The reserved game
partition is not used by this pilot; no reliable-game-statistics claim follows.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import stat
import subprocess
import sys
import time
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_SHA = '4b0a5ef8fd25565714e6b36a7020bc68b1cc2765afdc82a3b3d7a099e5c2ab81'
INITIAL_SHA = '85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5'
SHIPPED_SHA = 'dfe3534d51bb21024d1a400c37f0c1fbf0c8b96ea9a56a5f3cb5454813bfd641'
SEED = 20261127


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(4*1024**2), b''):
            h.update(block)
    return h.hexdigest()


def save(path, value):
    encoded = json.dumps(value, indent=2, allow_nan=False)
    with Path(path).open('x', encoding='utf-8') as f:
        f.write(encoded)


def game_id(name):
    match = re.search(r'-(\d{10})_\d+\.jpg$', Path(name).name)
    if not match:
        raise ValueError('Missing publisher game identifier')
    return match[1]


def game_split(groups):
    groups = sorted(set(groups))
    if len(groups) != 60:
        raise ValueError('Expected the pinned publisher 60-game corpus')
    random.Random(SEED).shuffle(groups)
    return {g: ('train' if i < 42 else 'validation' if i < 51 else 'reserved_test') for i, g in enumerate(groups)}


def labels(text):
    result = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 5:
            raise ValueError('Expected five YOLO label fields')
        cls = int(parts[0])
        box = list(map(float, parts[1:]))
        if cls not in range(4) or any(not math.isfinite(x) or not 0 <= x <= 1 for x in box) or min(box[2:]) <= 0:
            raise ValueError('Invalid publisher object label')
        result.append((cls, box))
    return result


def prepare(archive, dest):
    import cv2
    import yaml
    if dest.exists():
        raise FileExistsError('Choose a new preparation directory')
    if digest(archive) != ARCHIVE_SHA:
        raise ValueError('Archive hash differs from pinned publisher LFS object')
    with ZipFile(archive) as z:
        infos = z.infolist()
        if len(infos) > 10000 or sum(i.file_size for i in infos) > 4*1024**3:
            raise ValueError('Unexpected archive expansion')
        seen = set()
        for info in infos:
            name = info.filename
            target = (dest/name).resolve()
            if dest.resolve() not in target.parents or stat.S_ISLNK(info.external_attr >> 16) or name.casefold() in seen:
                raise ValueError('Unsafe or duplicate archive member')
            seen.add(name.casefold())
        names = yaml.safe_load(z.read('yolo/data.yaml'))['names']
        if names != ['basketball', 'hoop', 'player', 'referee']:
            raise ValueError('Publisher class mapping changed')
        images = sorted(n for n in z.namelist() if re.fullmatch(r'yolo/(train|val|test)/images/[^/]+\.jpg', n))
        if len(images) != 1800:
            raise ValueError('Unexpected publisher image count')
        partition = game_split(game_id(n) for n in images)
        dest.mkdir(parents=True)
        rows, duplicates, excluded = [], {}, []
        # Retain original source layout; use a new versioned game protocol below.
        for image in images:
            label = image.replace('/images/', '/labels/').replace('.jpg', '.txt')
            raw_image, raw_label = z.read(image), z.read(label)
            eligible = True
            try:
                objects = labels(raw_label.decode('utf-8-sig'))
            except ValueError as error:
                eligible, objects = False, []
                excluded.append({'source_image':image,'source_label':label,'reason':str(error)})
            hashed = hashlib.sha256(raw_image).hexdigest()
            group = game_id(image)
            if hashed in duplicates and duplicates[hashed] != group:
                raise ValueError('Duplicate image crosses publisher game identifiers')
            duplicates[hashed] = group
            for path, raw in ((image, raw_image), (label, raw_label)):
                output = dest/path
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(raw)
            rows.append({'source_image':image, 'source_label':label, 'publisher_game_id':group,
                         'new_split':partition[group], 'image_sha256':hashed,
                         'label_sha256':hashlib.sha256(raw_label).hexdigest(), 'objects':len(objects),
                         'eligible_for_pilot':eligible})
        selected = {}
        for split, count in (('train',64), ('validation',32)):
            by_game = defaultdict(list)
            for row in rows:
                if row['new_split'] == split and row['eligible_for_pilot']:
                    by_game[row['publisher_game_id']].append(row)
            balanced = [group[i] for i in range(30) for _,group in sorted(by_game.items()) if i < len(group)]
            selected[split] = balanced[:count]
            for row in selected[split]:
                image = cv2.imread(str(dest/row['source_image']))
                if image is None:
                    raise ValueError('Image failed decode')
                target = dest/'pilot'/split/'images'/Path(row['source_image']).name
                target.parent.mkdir(parents=True, exist_ok=True)
                if not cv2.imwrite(str(target), cv2.resize(image,(320,240),interpolation=cv2.INTER_AREA)):
                    raise OSError('Failed to write pilot derivative')
                label = target.parent.parent/'labels'/target.with_suffix('.txt').name
                label.parent.mkdir(parents=True, exist_ok=True)
                label.write_bytes((dest/row['source_label']).read_bytes())
                row['pilot_derivative_sha256'] = digest(target)
        config = {'path':str((dest/'pilot').resolve()), 'train':'train/images',
                  'val':'validation/images', 'names':names}
        (dest/'pilot.yaml').write_text(yaml.safe_dump(config,sort_keys=False),encoding='utf-8')
        save(dest/'manifest.json',{'archive_sha256':ARCHIVE_SHA,'seed':SEED,'groups':partition,
             'split_images':dict(Counter(r['new_split'] for r in rows)), 'images':rows,
             'source_images':len(rows),'eligible_images':sum(r['eligible_for_pilot'] for r in rows),
             'excluded_images':excluded,
             'pilot_images':{s:[r['source_image'] for r in selected[s]] for s in selected},
             'transform':'Full image resize to320x240, normalized labels unchanged; development low-resolution condition',
             'reserved_test_used':False,'scope':'Publisher object labels and game IDs; not whole-video attempt/outcome labels'})
    print(json.dumps({'prepared':str(dest),'pilot_train':64,'pilot_validation':32,'reserved_test_used':False}))


def train(prepared, output):
    if output.exists():
        raise FileExistsError('Choose a new training directory')
    initial = ROOT/'cv/models/yolo11s.pt'
    shipped = ROOT/'cv/models/ebard-yolov8n.pt'
    if digest(initial) != INITIAL_SHA or digest(shipped) != SHIPPED_SHA:
        raise ValueError('Initial local COCO checkpoint changed')
    manifest = json.loads((prepared/'manifest.json').read_text())
    if set(manifest['groups'].values()) != {'train','validation','reserved_test'} or manifest['reserved_test_used']:
        raise ValueError('Invalid frozen data protocol')
    for row in manifest['images']:
        if row['source_image'] in sum(manifest['pilot_images'].values(), []):
            if digest(prepared/row['source_image']) != row['image_sha256'] or digest(prepared/row['source_label']) != row['label_sha256']:
                raise ValueError('Pilot source data changed')
            derivative = prepared/'pilot'/row['new_split']/'images'/Path(row['source_image']).name
            derivative_label = derivative.parent.parent/'labels'/derivative.with_suffix('.txt').name
            if digest(derivative) != row['pilot_derivative_sha256'] or digest(derivative_label) != row['label_sha256']:
                raise ValueError('Pilot derivative changed')
    config_dir = ROOT/'data/local-training-2026-11-27/runtime'
    (config_dir/'Ultralytics').mkdir(parents=True, exist_ok=True)
    os.environ.update(YOLO_CONFIG_DIR=str(config_dir),YOLO_OFFLINE='true',YOLO_AUTOINSTALL='false',WANDB_MODE='disabled')
    import torch
    torch.set_num_threads(4)
    from ultralytics import YOLO, settings
    settings.update({key:False for key in ('sync','clearml','comet','dvc','mlflow','raytune','tensorboard','wandb')})
    settings.update({'datasets_dir':str(prepared.resolve()), 'runs_dir':str(output.parent.resolve()),
                     'weights_dir':str((ROOT/'cv/models').resolve())})
    args = dict(data=str(prepared/'pilot.yaml'),epochs=1,imgsz=704,batch=2,nbs=2,workers=0,device='cpu',amp=False,
                seed=SEED,deterministic=True,cache=False,plots=False,freeze=10,warmup_epochs=0,
                optimizer='AdamW',lr0=.001,mosaic=0,close_mosaic=0,save=True,
                project=str(output.parent.resolve()),name=output.name,exist_ok=False)
    recipe = {'initial_weights_sha256':INITIAL_SHA,'data_manifest_sha256':digest(prepared/'manifest.json'),
              'data_yaml_sha256':digest(prepared/'pilot.yaml'),'utility_sha256':digest(__file__),
              'arguments':args,'cpu_threads':4,'paid_services':False,'private_footage':False,
              'scope':'One-epoch 64-image CPU feasibility pilot, not a release model or shot-accuracy result'}
    recipe_path = output.parent/(output.name+'-recipe.json')
    save(recipe_path,recipe)
    started = time.perf_counter()
    model = YOLO(str(initial))
    # Public callbacks restore the local CPU cap after device setup.
    model.add_callback('on_train_start',lambda _:torch.set_num_threads(4))
    model.add_callback('on_val_start',lambda _:torch.set_num_threads(4))
    model.train(**args)
    actual = Path(model.trainer.save_dir).resolve()
    if (actual != output.resolve() or digest(initial) != INITIAL_SHA or digest(shipped) != SHIPPED_SHA
            or digest(__file__) != recipe['utility_sha256']):
        raise ValueError('Unexpected output location or initial model mutation')
    checkpoint = actual/'weights/best.pt'
    save(actual/'pilot-result.json',{'recipe':str(recipe_path),'recipe_sha256':digest(recipe_path),
        'checkpoint_sha256':digest(checkpoint),'elapsed_seconds':time.perf_counter()-started,
        'metrics':{k:float(v) for k,v in model.metrics.results_dict.items()},
        'observed_cpu_threads_after_training':torch.get_num_threads(),
        'reserved_test_used':False,'production_model_changed':False,'qualification':'experimental_only'})
    print('Local CPU pilot finished; production weights unchanged')



FROZEN_MANIFEST_SHA = 'bf2b0a43fae7a0226c0ae58ce982241af12e650364221bc80d81d3abc3087fe4'
TWO_NAMES = ['basketball', 'hoop']


def two_class_labels(text):
    """Keep publisher classes 0/1; player/referee-only frames become negatives."""
    return ''.join(f"{cls} {' '.join(format(v, '.12g') for v in box)}\n"
                   for cls, box in labels(text) if cls in (0, 1))


def selected_rows(manifest):
    """Validate partition metadata before opening any selected source file."""
    if manifest['reserved_test_used'] or manifest['groups'] != game_split(manifest['groups']):
        raise ValueError('Invalid frozen game partition')
    rows = {r['source_image']: r for r in manifest['images']}
    if len(rows) != len(manifest['images']):
        raise ValueError('Duplicate manifest row')
    result, seen = {}, set()
    for split in ('train', 'validation'):
        result[split] = []
        for name in manifest['pilot_images'][split]:
            row = rows[name]
            if (name in seen or not row['eligible_for_pilot'] or row['new_split'] != split
                    or manifest['groups'][row['publisher_game_id']] != split
                    or game_id(name) != row['publisher_game_id']):
                raise ValueError('Selected image violates split isolation')
            seen.add(name)
            result[split].append(row)
    return result


def checked_path(base, relative):
    target = (base/relative).resolve()
    if base.resolve() not in target.parents:
        raise ValueError('Data path escapes preparation')
    return target


def build_two_class(prepared, dest):
    import yaml
    if dest.exists():
        raise FileExistsError('Choose a new two-class directory')
    manifest_path = prepared/'manifest.json'
    if digest(manifest_path) != FROZEN_MANIFEST_SHA:
        raise ValueError('Frozen prepared-v2 manifest changed')
    manifest = json.loads(manifest_path.read_text())
    selected = selected_rows(manifest)
    # Verify everything before writing; never traverse or open reserved-test images.
    staged, counts = [], {}
    for split, rows in selected.items():
        counts[split] = Counter(images=0, negatives=0, basketball=0, hoop=0)
        for row in rows:
            source = checked_path(prepared, row['source_image'])
            source_label = checked_path(prepared, row['source_label'])
            image = prepared/'pilot'/split/'images'/source.name
            label = image.parent.parent/'labels'/image.with_suffix('.txt').name
            for path, expected in ((source, row['image_sha256']), (source_label, row['label_sha256']),
                                   (image, row['pilot_derivative_sha256']), (label, row['label_sha256'])):
                if digest(path) != expected:
                    raise ValueError('Pilot source or derivative changed')
            transformed = two_class_labels(source_label.read_text(encoding='utf-8-sig'))
            staged.append((split, row, image, transformed))
            counts[split]['images'] += 1
            counts[split]['negatives'] += not transformed
            counts[split].update(TWO_NAMES[c] for c, _ in labels(transformed))
    dest.mkdir(parents=True)
    output_rows = []
    for split, row, image, transformed in staged:
        target = dest/split/'images'/image.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(image.read_bytes())
        label = target.parent.parent/'labels'/target.with_suffix('.txt').name
        label.parent.mkdir(parents=True, exist_ok=True)
        label.write_bytes(transformed.encode('utf-8'))
        output_rows.append({**row, 'image':target.relative_to(dest).as_posix(),
                            'label':label.relative_to(dest).as_posix(),
                            'transformed_label_sha256':digest(label)})
    config = {'path':str(dest.resolve()), 'train':'train/images', 'val':'validation/images', 'names':TWO_NAMES}
    (dest/'two.yaml').write_text(yaml.safe_dump(config,sort_keys=False),encoding='utf-8')
    save(dest/'manifest.json', {'frozen_manifest_sha256':FROZEN_MANIFEST_SHA,
         'class_mapping':{'0':0,'1':1,'2':None,'3':None}, 'counts':counts, 'images':output_rows,
         'yaml_sha256':digest(dest/'two.yaml'), 'reserved_test_used':False,
         'transform':'Byte-identical frozen 320x240 derivatives; labels filtered to publisher classes 0/1'})


def verify_two_class(data, expected_manifest):
    if digest(data/'manifest.json') != expected_manifest:
        raise ValueError('Two-class manifest changed')
    m = json.loads((data/'manifest.json').read_text())
    if m['reserved_test_used'] or m['frozen_manifest_sha256'] != FROZEN_MANIFEST_SHA:
        raise ValueError('Two-class protocol changed')
    if digest(data/'two.yaml') != m['yaml_sha256']:
        raise ValueError('Two-class YAML changed')
    games, paths = {}, set()
    for row in m['images']:
        split = row['new_split']
        game = row['publisher_game_id']
        if (split not in ('train','validation') or games.setdefault(game,split) != split
                or row['image'] in paths or Path(row['image']).parts[:2] != (split,'images')
                or Path(row['label']).parts[:2] != (split,'labels')):
            raise ValueError('Two-class split isolation changed')
        paths.add(row['image'])
        if (digest(checked_path(data,row['image'])) != row['pilot_derivative_sha256']
                or digest(checked_path(data,row['label'])) != row['transformed_label_sha256']):
            raise ValueError('Two-class image or label changed')
        if any(c not in (0,1) for c,_ in labels((data/row['label']).read_text())):
            raise ValueError('Two-class label mapping changed')
    # An added image or stale label must not silently enter a directory-based loader.
    for split in ('train','validation'):
        for kind, key in (('images','image'),('labels','label')):
            actual = {p.relative_to(data).as_posix() for p in (data/split/kind).iterdir()}
            if actual != {r[key] for r in m['images'] if r['new_split'] == split}:
                raise ValueError('Unexpected two-class dataset file')
    return m


def local_runtime():
    config = ROOT/'data/local-training-2026-11-28/runtime'
    (config/'Ultralytics').mkdir(parents=True, exist_ok=True)
    os.environ.update(YOLO_CONFIG_DIR=str(config), YOLO_OFFLINE='true', YOLO_AUTOINSTALL='false',
                      WANDB_MODE='disabled', OMP_NUM_THREADS='4', MKL_NUM_THREADS='4')
    import torch
    from ultralytics import settings
    torch.set_num_threads(4)
    settings.update({key:False for key in ('sync','clearml','comet','dvc','mlflow','raytune','tensorboard','wandb')})
    return torch


def declare_two_class(data, output, recipe_path):
    if output.exists():
        raise FileExistsError('Training output exists')
    for name, sha in (('yolo11s.pt',INITIAL_SHA),('ebard-yolov8n.pt',SHIPPED_SHA)):
        if digest(ROOT/'cv/models'/name) != sha:
            raise ValueError('Cached model changed')
    manifest_sha = digest(data/'manifest.json')
    verify_two_class(data,manifest_sha)
    args = dict(data=str((data/'two.yaml').resolve()), epochs=3, imgsz=640, batch=2, nbs=2,
                workers=0, device='cpu', amp=False, seed=SEED, deterministic=True, cache=False,
                plots=False, freeze=10, warmup_epochs=0, optimizer='AdamW', lr0=.001,
                mosaic=0, close_mosaic=0, mixup=0, cutmix=0, hsv_h=0, hsv_s=0, hsv_v=0,
                translate=0, scale=0, fliplr=0, save=True, val=True, cls_remap=False,
                project=str(output.parent.resolve()),name=output.name,exist_ok=False)
    save(recipe_path, {'arguments':args,'data_manifest_sha256':manifest_sha,
         'utility_sha256':digest(__file__),'initial_sha256':INITIAL_SHA,'shipped_sha256':SHIPPED_SHA,
         'initialization':'YOLO11s COCO shared compatible tensors; nc=2 head; incompatible classifier tensors freshly initialized; no class-name remapping',
         'cpu_threads':4,'training_subprocess_limit_seconds':300,'planned_optimizer_steps':96,
         'validation':{'imgsz':640,'batch':2,'rect':False,'conf':.001,'iou':.7,'max_det':300,'classes':[0,1]},
         'reserved_test_used':False,'promotion':False,'sweep':False,
         'scope':'Frozen 64/32 publisher object development subset; not shot accuracy'})


def read_recipe(data, recipe_path, training_utility=None):
    recipe = json.loads(recipe_path.read_text())
    if digest(training_utility or __file__) != recipe['utility_sha256']:
        raise ValueError('Utility changed after predeclaration')
    verify_two_class(data,recipe['data_manifest_sha256'])
    for name,key in (('yolo11s.pt','initial_sha256'),('ebard-yolov8n.pt','shipped_sha256')):
        if digest(ROOT/'cv/models'/name) != recipe[key]:
            raise ValueError('Cached model changed')
    return recipe


def fit_two_class(data, recipe_path):
    recipe = read_recipe(data,recipe_path)
    output = Path(recipe['arguments']['project'])/recipe['arguments']['name']
    if output.exists():
        raise FileExistsError('Training output exists')
    torch = local_runtime()
    from ultralytics import YOLO
    model = YOLO(str(ROOT/'cv/models/yolo11s.pt'))
    observed = {'optimizer_steps':0}
    before = {}
    def on_start(trainer):
        torch.set_num_threads(4)
        if trainer.model.model[-1].nc != 2 or trainer.accumulate != 1:
            raise ValueError('Wrong head or accumulation')
        before.update({k:v.detach().clone() for k,v in trainer.model.named_parameters() if v.requires_grad})
        trainer.optimizer.register_step_post_hook(lambda *_: observed.update(optimizer_steps=observed['optimizer_steps']+1))
        observed.update(head_nc=2,accumulate=int(trainer.accumulate),threads=torch.get_num_threads())
    def on_end(trainer):
        observed['changed_trainable_tensors'] = sum(not torch.equal(before[k],v.detach())
            for k,v in trainer.model.named_parameters() if k in before)
    model.add_callback('on_pretrain_routine_start',lambda _:torch.set_num_threads(4))
    model.add_callback('on_train_start',on_start)
    model.add_callback('on_train_end',on_end)
    model.add_callback('on_val_start',lambda _:torch.set_num_threads(4))
    started = time.perf_counter()
    model.train(**recipe['arguments'])
    if not observed['optimizer_steps'] or not observed['changed_trainable_tensors']:
        raise ValueError('No actual optimization observed')
    checkpoint = output/'weights/best.pt'
    read_recipe(data,recipe_path)
    save(output/'training-result.json', {**observed,'elapsed_seconds':time.perf_counter()-started,
         'checkpoint_sha256':digest(checkpoint),'recipe_sha256':digest(recipe_path),
         'reserved_test_used':False,'production_model_changed':False})


def bounded_train(data, recipe_path):
    recipe = read_recipe(data,recipe_path)
    output = Path(recipe['arguments']['project'])/recipe['arguments']['name']
    if output.exists():
        raise FileExistsError('Training output exists')
    with (recipe_path.parent/'training-console.log').open('x',encoding='utf-8') as log:
        try:
            subprocess.run([sys.executable,str(Path(__file__).resolve()),'_fit-two',str(data),str(recipe_path)],
                           stdout=log,stderr=subprocess.STDOUT,check=True,
                           timeout=recipe['training_subprocess_limit_seconds'])
        except subprocess.TimeoutExpired:
            save(recipe_path.parent/'training-timeout.json',{'limit_seconds':300,'eligible_for_comparison':False})
            raise RuntimeError('Training exceeded hard 300-second limit; no automatic retry')



def per_class_metrics(metrics):
    """Normalize the validator's NumPy scalars to portable JSON numbers."""
    return [{k:(int(v) if k in ('Images','Instances') else str(v) if k == 'Class' else float(v))
             for k,v in row.items()} for row in metrics.summary(decimals=9)]

def compare_two_class(data, recipe_path, result_path, training_utility=None):
    recipe = read_recipe(data,recipe_path,training_utility)
    output = Path(recipe['arguments']['project'])/recipe['arguments']['name']
    trained = json.loads((output/'training-result.json').read_text())
    checkpoint = output/'weights/best.pt'
    if digest(checkpoint) != trained['checkpoint_sha256'] or trained['recipe_sha256'] != digest(recipe_path):
        raise ValueError('Candidate checkpoint or recipe changed')
    torch = local_runtime()
    from ultralytics import YOLO
    results, batches = {}, {}
    for name,weights in (('shipped',ROOT/'cv/models/ebard-yolov8n.pt'),('candidate',checkpoint)):
        model = YOLO(str(weights))
        seen = []
        model.add_callback('on_val_start',lambda _:torch.set_num_threads(4))
        from ultralytics.models.yolo.detect.val import DetectionValidator
        class InputAuditValidator(DetectionValidator):
            def preprocess(self, batch):
                batch = super().preprocess(batch)
                seen.append({'files':[Path(p).name for p in batch['im_file']],
                             'shape':list(batch['img'].shape),
                             'tensor_sha256':hashlib.sha256(batch['img'].cpu().numpy().tobytes()).hexdigest()})
                return batch

            def postprocess(self, predictions):
                outputs = super().postprocess(predictions)
                return [{k:v[(row['cls'] == 0) | (row['cls'] == 1)] for k,v in row.items()}
                        for row in outputs]
        metrics = model.val(validator=InputAuditValidator,data=str((data/'two.yaml').resolve()),device='cpu',workers=0,
             plots=False,save=False,save_json=False,half=False,augment=False,
             project=str(recipe_path.parent.resolve()),name=name+'-validation',exist_ok=False,
             **recipe['validation'])
        results[name] = {'weights_sha256':digest(weights),'per_class':per_class_metrics(metrics),
                         'aggregate':{k:float(v) for k,v in metrics.results_dict.items()}}
        batches[name] = seen
    if not batches['shipped'] or batches['shipped'] != batches['candidate']:
        raise ValueError('Validation preprocessing or image order differs')
    read_recipe(data,recipe_path,training_utility)
    expected_files = [Path(r['image']).name for r in json.loads((data/'manifest.json').read_text())['images']
                      if r['new_split'] == 'validation']
    actual_files = [f for batch in batches['shipped'] for f in batch['files']]
    if sorted(actual_files) != sorted(expected_files):
        raise ValueError('Validation did not evaluate every declared image exactly once')
    save(result_path, {'models':results,'validation_batches':batches,'identical_model_inputs':True,
         'recipe_sha256':digest(recipe_path),'reporting_utility_sha256':digest(__file__),'training':trained,'reserved_test_used':False,
         'production_model_changed':False,'scope':'Object boxes only, not shot outcomes; P/R at validator best-F1 operating point'})

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    p = sub.add_parser('prepare');p.add_argument('archive',type=Path);p.add_argument('dest',type=Path)
    p = sub.add_parser('train');p.add_argument('prepared',type=Path);p.add_argument('output',type=Path)
    for command in ('declare-two','train-two','_fit-two','compare-two'):
        p = sub.add_parser(command); p.add_argument('data',type=Path); p.add_argument('recipe',type=Path)
        if command == 'compare-two':
            p.add_argument('--training-utility',type=Path,help='Archived training source, hash-checked against the recipe; reporting fixes only')
        if command in ('declare-two','compare-two'):
            p.add_argument('output',type=Path)
    p = sub.add_parser('build-two'); p.add_argument('prepared',type=Path); p.add_argument('dest',type=Path)
    args = parser.parse_args()
    if args.command == 'prepare':
        prepare(args.archive,args.dest)
    elif args.command == 'train':
        train(args.prepared,args.output)
    elif args.command == 'build-two':
        build_two_class(args.prepared,args.dest)
    elif args.command == 'declare-two':
        declare_two_class(args.data,args.output,args.recipe)
    elif args.command == 'train-two':
        bounded_train(args.data,args.recipe)
    elif args.command == '_fit-two':
        fit_two_class(args.data,args.recipe)
    elif args.command == 'compare-two':
        compare_two_class(args.data,args.recipe,args.output,args.training_utility)


if __name__ == '__main__':
    main()
