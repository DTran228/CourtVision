"""Explicitly authorized corrected attempt; preserve the shipped fused network."""
from copy import deepcopy
import math
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import time

BASE = runpy.run_path('C:/dev/CourtVision/data/local-finetune-2026-11-28/experiment.py')
ROOT, DATA, MODEL = (BASE[k] for k in ('ROOT','DATA','MODEL'))
WORK, EVID = BASE['WORK']/'v3', BASE['EVID']/'v3'
sha, save, read = (BASE[k] for k in ('sha','save','read'))
TOL = {'atol':1e-6,'rtol':1e-6}

def runtime():
    (WORK/'runtime/Ultralytics').mkdir(parents=True,exist_ok=True)
    (WORK/'matplotlib').mkdir(parents=True,exist_ok=True)
    os.environ.update(YOLO_CONFIG_DIR=str(WORK/'runtime'),MPLCONFIGDIR=str(WORK/'matplotlib'),
        YOLO_OFFLINE='true',YOLO_AUTOINSTALL='false',WANDB_MODE='disabled',
        OMP_NUM_THREADS='4',MKL_NUM_THREADS='4')
    import torch
    from ultralytics import settings
    torch.set_num_threads(4)
    settings.update({k:False for k in ('sync','clearml','comet','dvc','mlflow','raytune','tensorboard','wandb')})
    settings.update({'datasets_dir':str(DATA),'runs_dir':str(WORK),'weights_dir':str(WORK)})
    return torch

def state_hash(model):
    h = hashlib.sha256()
    for key,value in sorted(model.state_dict().items()):
        h.update(json.dumps([key,list(value.shape),str(value.dtype)]).encode())
        h.update(value.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()

def tensors(value, torch):
    if isinstance(value,torch.Tensor):
        return [value]
    if isinstance(value,dict):
        value = value.values()
    return [tensor for child in value for tensor in tensors(child,torch)]

def sample(torch):
    import cv2
    import numpy as np
    from ultralytics.data.augment import LetterBox
    rows = [r for r in read(DATA/'manifest.json')['images'] if r['new_split']=='validation'][:2]
    images=[]
    for row in rows:
        image=cv2.imread(str(DATA/row['image']))
        image=LetterBox(new_shape=(704,704),auto=False,scaleup=True)(image=image)
        images.append(np.ascontiguousarray(image[:,:,::-1].transpose(2,0,1)))
    batch=torch.from_numpy(np.stack(images)).float()/255
    return batch, [r['image'] for r in rows]

def equivalent(candidate,reference,batch,torch):
    assert candidate.is_fused() and candidate.model[-1].nc==4
    assert candidate.names==reference.names
    a,b=candidate.state_dict(),reference.state_dict()
    assert a.keys()==b.keys() and all(torch.equal(a[k],b[k]) for k in a)
    was_training=candidate.training
    candidate.eval(); reference.eval()
    with torch.no_grad():
        actual=tensors(candidate(batch),torch)
        expected=tensors(reference(batch),torch)
    assert len(actual)==len(expected) and actual
    errors=[]
    for left,right in zip(actual,expected):
        assert left.shape==right.shape and torch.isfinite(left).all() and torch.isfinite(right).all()
        assert torch.allclose(left,right,**TOL)
        errors.append(float((left-right).abs().max()))
    candidate.train(was_training)
    assert state_hash(candidate)==state_hash(reference)
    return {'exact_full_state':True,'state_sha256':state_hash(candidate),
        'maximum_eval_error':max(errors),'eval_tensor_count':len(actual),'tolerance':TOL}

def trainer_class():
    from ultralytics.models.yolo.detect.train import DetectionTrainer
    class KeepFusedTrainer(DetectionTrainer):
        def get_model(self,cfg=None,weights=None,verbose=True):
            assert weights is not None and weights.is_fused() and weights.model[-1].nc==4
            return deepcopy(weights).float()
    return KeepFusedTrainer

def verify():
    BASE['verify']()
    recipe=read(EVID/'recipe.json')
    assert sha(__file__)==recipe['script_sha256']
    assert sha(WORK/'init.pt')==recipe['init_checkpoint_sha256']
    assert sha(EVID/'initialization.json')==recipe['initialization_report_sha256']
    return recipe

def prepare():
    assert Path.cwd().resolve()==ROOT and BASE['git']('rev-parse','HEAD')==BASE['HEAD']
    BASE['verify']()
    WORK.mkdir(exist_ok=False); EVID.mkdir(exist_ok=False)
    frozen={str(p.relative_to(ROOT)):sha(p) for base in (BASE['WORK'],BASE['EVID'])
        for p in base.rglob('*') if p.is_file() and 'v3' not in p.relative_to(base).parts}
    frozen.update({p:sha(ROOT/p) for p in ('data/selective-analysis-2026-11-28/fused_init_probe.py',
        'data/selective-analysis-2026-11-28/fused_init_probe.json')})
    save(EVID/'before.json',{'head':BASE['HEAD'],'files':BASE['fingerprint'](),'preserve_first_and_coordinator':frozen})
    torch=runtime()
    from ultralytics import YOLO
    original=YOLO(str(MODEL)).model.float().eval()
    adapter=object.__new__(trainer_class())
    initial=adapter.get_model(weights=original).eval()
    batch,files=sample(torch)
    identity=equivalent(initial,original,batch,torch)
    torch.save({'model':deepcopy(initial),'train_args':{}},WORK/'init.pt')
    reloaded=YOLO(str(WORK/'init.pt')).model.float().eval()
    reload_identity=equivalent(reloaded,original,batch,torch)
    save(EVID/'initialization.json',{'identity':identity,'reloaded_identity':reload_identity,
        'sample_files':files,'sample_shape':list(batch.shape),
        'sample_tensor_sha256':hashlib.sha256(batch.numpy().tobytes()).hexdigest(),
        'shipped_sha256':sha(MODEL),'init_checkpoint_sha256':sha(WORK/'init.pt'),
        'optimizer_updates':0,'initialization':'deepcopy of fused shipped DetectionModel; no reconstruction or remapping'})
    args=deepcopy(read(BASE['EVID']/'recipe.json')['arguments'])
    args.update(project=str(WORK),name='training')
    save(EVID/'recipe.json',{'arguments':args,'script_sha256':sha(__file__),
        'base_script_sha256':sha(BASE['WORK']/'experiment.py'),
        'init_checkpoint_sha256':sha(WORK/'init.pt'),'init_state_sha256':identity['state_sha256'],
        'initialization_report_sha256':sha(EVID/'initialization.json'),
        'shipped_sha256':sha(MODEL),'manifest_sha256':sha(DATA/'manifest.json'),
        'validation':read(BASE['EVID']/'recipe.json')['validation'],
        'training_subprocess_cap_seconds':240,'cpu_threads':4,'planned_optimizer_steps':96,
        'corrected_attempts_authorized':1,'automatic_retry':False,'promotion':False,'tolerance':TOL})
    (EVID/'experiment_v3.py').write_bytes(Path(__file__).read_bytes())
    verify()
    print({k:sha(p) for k,p in [('script',Path(__file__)),('recipe',EVID/'recipe.json'),('init',WORK/'init.pt')]})

def evaluate(name,weights):
    recipe=verify(); torch=runtime()
    from ultralytics import YOLO
    from ultralytics.models.yolo.detect.val import DetectionValidator
    batches=[]
    class Audit(DetectionValidator):
        def preprocess(self,batch):
            batch=super().preprocess(batch)
            keep=(batch['cls'].view(-1)==0)|(batch['cls'].view(-1)==1)
            for key in ('cls','bboxes','batch_idx'): batch[key]=batch[key][keep]
            assert torch.isfinite(batch['img']).all()
            batches.append({'files':[Path(p).name for p in batch['im_file']],
                'shape':list(batch['img'].shape),'dtype':str(batch['img'].dtype),
                'tensor_sha256':hashlib.sha256(batch['img'].cpu().numpy().tobytes()).hexdigest()})
            return batch
        def postprocess(self,predictions):
            return [{k:v[(row['cls']==0)|(row['cls']==1)] for k,v in row.items()}
                for row in super().postprocess(predictions)]
    model=YOLO(str(weights))
    assert list(model.names.values())==BASE['NAMES'] and model.model.model[-1].nc==4
    model.add_callback('on_val_start',lambda _:torch.set_num_threads(4))
    metrics=model.val(validator=Audit,data=str(DATA/'data.yaml'),device='cpu',workers=0,
        plots=False,save=False,save_json=False,half=False,augment=False,project=str(EVID),
        name=name+'-validation',exist_ok=False,**recipe['validation'])
    rows=[{k:(int(v) if k in ('Images','Instances') else str(v) if k=='Class' else float(v))
        for k,v in r.items()} for r in metrics.summary(decimals=9)]
    assert {r['Class'] for r in rows}=={'basketball','hoop'}
    assert batches==read(BASE['EVID']/'shipped.json')['batches']
    if name=='candidate': assert batches==read(EVID/'shipped.json')['batches']
    save(EVID/(name+'.json'),{'weights_sha256':sha(weights),'per_class':rows,'batches':batches,
        'identical_to_original_baseline_inputs':True,'recipe_sha256':sha(EVID/'recipe.json')})

def fit():
    recipe=verify(); assert not (WORK/'training').exists()
    torch=runtime()
    from ultralytics import YOLO
    reference=YOLO(str(MODEL)).model.float().eval()
    batch,files=sample(torch)
    model=YOLO(str(WORK/'init.pt'))
    observed={'optimizer_steps':0,'epoch_losses':[],'learning_rates':[]}; before={}; frozen={}
    def start(t):
        torch.set_num_threads(4)
        assert t.accumulate==1 and list(t.model.names.values())==BASE['NAMES']
        identity=equivalent(t.model,reference,batch,torch)
        assert identity['state_sha256']==recipe['init_state_sha256']
        assert all(not p.requires_grad for k,p in t.model.named_parameters() if int(k.split('.')[1])<10)
        assert all(p.requires_grad for k,p in t.model.named_parameters() if int(k.split('.')[1])>=10 and '.dfl.' not in k)
        before.update({k:p.detach().clone() for k,p in t.model.named_parameters() if p.requires_grad})
        frozen.update({k:p.detach().clone() for k,p in t.model.named_parameters() if not p.requires_grad})
        observed.update(initialization=identity,threads=torch.get_num_threads(),head_nc=4,accumulate=1)
        save(EVID/'actual-trainer-initialization.json',{**identity,'sample_files':files,
            'sample_tensor_sha256':hashlib.sha256(batch.numpy().tobytes()).hexdigest(),
            'trainable_tensors':len(before),'frozen_tensors':len(frozen),'optimizer_steps':0})
        def step(*_):
            observed['optimizer_steps']+=1
            assert all(torch.isfinite(p).all() for p in t.model.parameters())
            assert all(torch.equal(frozen[k],p) for k,p in t.model.named_parameters() if k in frozen)
        t.optimizer.register_step_post_hook(step)
    def epoch(t):
        values = t.tloss.values() if isinstance(t.tloss, dict) else t.tloss
        losses = [float(v) for v in values]
        assert losses and all(math.isfinite(v) for v in losses)
        observed['epoch_losses'].append(losses)
        observed['learning_rates'].append([float(g['lr']) for g in t.optimizer.param_groups])
    def end(t):
        observed['changed_trainable_tensors']=sum(not torch.equal(before[k],p.detach()) for k,p in t.model.named_parameters() if k in before)
    model.add_callback('on_pretrain_routine_start',lambda _:torch.set_num_threads(4))
    model.add_callback('on_train_start',start); model.add_callback('on_train_epoch_end',epoch)
    model.add_callback('on_train_end',end); model.add_callback('on_val_start',lambda _:torch.set_num_threads(4))
    started=time.perf_counter()
    model.train(trainer=trainer_class(),**recipe['arguments'])
    assert observed['optimizer_steps']==96 and observed['changed_trainable_tensors']>0
    assert len(observed['epoch_losses'])==3
    checkpoint=WORK/'training/weights/best.pt'; loaded=YOLO(str(checkpoint))
    assert all(torch.isfinite(v).all() for v in loaded.model.state_dict().values())
    verify()
    save(EVID/'training-result.json',{**observed,'elapsed_seconds':time.perf_counter()-started,
        'checkpoint_sha256':sha(checkpoint),'recipe_sha256':sha(EVID/'recipe.json'),
        'finite_checkpoint':True,'metrics':{k:float(v) for k,v in model.metrics.results_dict.items()}})

def run():
    verify(); evaluate('shipped',MODEL)
    assert not (WORK/'training').exists()
    started=time.perf_counter()
    with (EVID/'training-console.log').open('x',encoding='utf-8') as log:
        try:
            result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'_fit'],
                stdout=log,stderr=subprocess.STDOUT,timeout=240,check=True)
        except (subprocess.TimeoutExpired,subprocess.CalledProcessError) as error:
            save(EVID/'failure.json',{'error':str(error),'elapsed_seconds':time.perf_counter()-started,
                'training_cap_seconds':240,'automatic_retry':False})
            raise
    save(EVID/'subprocess.json',{'exit_code':result.returncode,'elapsed_seconds':time.perf_counter()-started,
        'training_cap_seconds':240,'corrected_attempts':1})
    evaluate('candidate',WORK/'training/weights/best.pt')

if __name__=='__main__':
    {'prepare':prepare,'run':run,'_fit':fit}[sys.argv[1]]()
