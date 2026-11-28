"""Final integrity/result checks; never opens reserved media or runs training."""
import ast
import importlib.metadata
import json
from pathlib import Path
import runpy

x=runpy.run_path('C:/dev/CourtVision/data/local-finetune-2026-11-28/experiment_v2.py')
x['verify']()
root,evid,work=x['ROOT'],x['EVID'],x['WORK']
before=x['read'](evid/'before.json')
after=x['BASE']['fingerprint']()
changed=[p for p,h in before['files'].items() if after.get(p)!=h]
added=sorted(set(after)-set(before['files']))
preserved=before['preserve_first_and_coordinator']
assert all(x['sha'](root/p)==h for p,h in preserved.items())
assert not changed and not added
assert x['BASE']['git']('rev-parse','HEAD')==before['head']
assert x['sha'](evid/'experiment_v2.py')==x['sha'](work.parent/'experiment_v2.py')
ast.parse((work.parent/'experiment_v2.py').read_text())
ast.parse(Path(__file__).read_text())
baseline=x['read'](evid/'shipped.json')
assert baseline['batches']==x['read'](evid.parent/'shipped.json')['batches']
actual=x['read'](evid/'actual-trainer-initialization.json')
assert actual['exact_full_state'] and actual['maximum_eval_error']==0
assert actual['sample_tensor_sha256']==x['read'](evid/'initialization.json')['sample_tensor_sha256']
failure=x['read'](evid/'failure.json')
assert failure['elapsed_seconds']<300 and not failure['automatic_retry']
log=(evid/'training-console.log').read_text(encoding='utf-8')
assert '32/32' in log and "must be Tensor, not dict" in log
assert not list((work/'training').rglob('*.pt'))
assert not (evid/'candidate.json').exists() and not (evid/'training-result.json').exists()
x['save'](evid/'result.json',{'outcome':'epoch-end loss audit callback TypeError; no candidate',
    'baseline':baseline['per_class'],'candidate':None,'matched_candidate_inputs':None,
    'corrected_training_attempts':1,'completed_training_batches':32,
    'optimizer_updates_reconstructed':32,'durable_post_step_counter':None,
    'update_evidence':'All 32 progress entries follow optimizer_step; accumulation=1, no warmup, AMP disabled, no recovery/skip. Post-step finite-parameter and frozen-state guards raised no error. In-memory counter was not saved before callback exception.',
    'rounded_final_running_losses':{'box_loss':.6929,'cls_loss':.3967,'dfl_loss':.9056},
    'candidate_finiteness':None,'completed_epochs_with_validation_and_save':0,
    'initialization_identity':actual,'elapsed_seconds':failure['elapsed_seconds'],
    'recipe_sha256':x['sha'](evid/'recipe.json'),'reserved_media_opened':False,'promotion':False})
library=root/'data/production-clean-venv-2026-11-27/Lib/site-packages/ultralytics'
x['save'](evid/'environment.json',{'packages':{k:importlib.metadata.version(k) for k in
    ('torch','torchvision','ultralytics','numpy','opencv-python','PyYAML')},
    'installed_source_hashes':{p:x['sha'](library/p) for p in
    ('engine/model.py','engine/trainer.py','models/yolo/detect/train.py','models/yolo/detect/val.py','nn/tasks.py','data/augment.py')}})
x['save'](evid/'checks.json',{'head':before['head'],'preserved_source_files':len(before['files']),
    'first_attempt_and_coordinator_files_unchanged':len(preserved),
    'changed_preexisting_files':changed,'added_outside_owned_evidence':added,
    'verified_original_image_label_pairs':96,'reserved_media_opened':False,
    'reconstructed_optimizer_steps':32,'durable_post_step_counter':None,'actual_full_state_identity':True,
    'actual_real_input_maximum_error':actual['maximum_eval_error'],
    'finite_checkpoint':None,'baseline_batches_match_first_attempt':16,'candidate_validation':None,
    'archived_script_matches':True,'script_ast_valid':True})
(evid/'verify_artifacts.py').write_bytes(Path(__file__).read_bytes())
print(json.dumps({'preserved_files':len(before['files']),'preserved_first_and_coordinator':len(preserved),
    'initialization_max_error':actual['maximum_eval_error'],'failure_seconds':failure['elapsed_seconds'],
    'candidate':None,'optimizer_updates_reconstructed':32}))
