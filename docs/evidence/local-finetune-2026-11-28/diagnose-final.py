"""Read-only checkpoint layout diagnosis after the single failed training attempt."""
import runpy
from pathlib import Path

experiment = runpy.run_path('C:/dev/CourtVision/data/local-finetune-2026-11-28/experiment.py')
torch = experiment['runtime']()
experiment['verify']()
from ultralytics import YOLO
from ultralytics.nn.tasks import DetectionModel

shipped = YOLO(str(experiment['MODEL'])).model
# Construct/load only: never call train, fit, optimizer.step, or validation.
target = DetectionModel(shipped.yaml, nc=4, ch=3, verbose=False)
target.load(shipped, verbose=False)
source_state, target_state = shipped.state_dict(), target.state_dict()
source_head, target_head = shipped.model[-1].state_dict(), target.model[-1].state_dict()
shared = sorted(k for k in target_state if k in source_state and source_state[k].shape == target_state[k].shape)
missing = sorted(set(target_head)-set(source_head))
extra = sorted(set(source_head)-set(target_head))
classifier = sorted(k for k in target_head if k.startswith('cv3.') and k.split('.')[2] == '2')
result = {
    'training_invoked':False,
    'shipped_fused':shipped.is_fused(), 'default_training_layout_fused':target.is_fused(),
    'shipped_head_nc':shipped.model[-1].nc,'default_training_head_nc':target.model[-1].nc,
    'shipped_model_tensors':len(source_state),'default_training_model_tensors':len(target_state),
    'compatible_tensor_keys':len(shared),
    'compatible_tensors_equal_after_load':all(torch.equal(source_state[k],target_state[k]) for k in shared),
    'head_keys_absent_in_shipped':missing,'shipped_head_keys_absent_in_training_layout':extra,
    'final_classifier_keys':classifier,
    'final_classifier_tensors_retained':all(k in source_head and torch.equal(source_head[k],target_head[k]) for k in classifier),
    'exact_head_preservation':not missing and not extra and all(torch.equal(source_head[k],target_head[k]) for k in target_head),
    'source_checkpoint_finite':all(torch.isfinite(v).all().item() for v in source_state.values()),
    'actual_optimizer_steps':0,
    'zero_update_evidence':'on_train_start callback raised before the epoch loop and optimizer post-step hook registration',
    'candidate_checkpoint_exists':(experiment['WORK']/'training/weights/best.pt').exists(),
    'training_results_csv_exists':(experiment['WORK']/'training/results.csv').exists(),
    'diagnostic_script_sha256':experiment['sha'](__file__),
}
assert result['shipped_fused'] and not result['exact_head_preservation']
assert result['source_checkpoint_finite'] and not result['candidate_checkpoint_exists']
experiment['save'](experiment['EVID']/'diagnosis-final.json',result)
(experiment['EVID']/'diagnose-final.py').write_bytes(Path(__file__).read_bytes())
print({k:v for k,v in result.items() if not isinstance(v,list)})
