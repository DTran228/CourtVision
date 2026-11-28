# Corrected fused-initialization attempt

Result: equivalent fused initialization succeeded, and the first 32 training batches ran. My epoch-end loss audit then aborted the one authorized corrected attempt because it assumed a Tensor while this installed trainer supplies a dictionary. No trained checkpoint was saved and no candidate evaluation exists. This is an experiment implementation failure, not a negative detector result. No further training attempt was made.

## Authorization and preservation

The coordinator explicitly authorized one corrected attempt after the first pre-update failure, then permitted a tiny one-off DetectionTrainer.get_model override that deep-copies the fused shipped model. The latest direction supplied a read-only black-input/autograd probe and required exact identity at the actual trainer plus representative real input. All three comments were applied. No BN reconstruction was used, and equality checks were strengthened to cover the complete network.

Actual cwd: `C:/dev/CourtVision`. HEAD remains `fd61bf57626e67e6cac0daa9e8a96b577d150910`. The 664 pre-existing source/evidence/model fingerprints match. Another 221 first-attempt/coordinator artifact hashes match, including the coordinator probe and all earlier experiment evidence. The first report, recipe, scripts, logs, failure record, baseline, and artifact index are unchanged. All new output is in the two owned experiment directories, with fresh `v2/` output and recipe paths. No product/runtime source edits, new dependencies, installs, paid services, private uploads, commits, deployment, or promotion.

## Initialization and fixed recipe

Installed model/trainer paths were inspected: YOLO.train invokes the provided trainer's get_model with the loaded checkpoint, and the default get_model would reconstruct an unfused architecture. The correction is a local get_model override returning `deepcopy(weights).float()`. Fused convolution layers remain differentiable; this preserves their biases and the entire four-class architecture without recreating missing normalization state. The normal trainer freeze setup handles trainable weights.

Preflight compared all state keys/tensors exactly and all six flattened eval-output tensors on two selected real validation images, using the fixed 704x704 letterboxed FP32 input. The declared tolerance was atol=rtol=1e-6; maximum error was **0**. The initializer was saved and reloaded, then passed the same checks. Before optimization, the actual trainer passed exact full-state equality and real-input output checks again, with maximum error **0**. Its 72 trainable tensors and 55 frozen tensors matched the intended freeze rules. See `initialization.json` and `actual-trainer-initialization.json`.

The exact prepared-v2 64 train / 32 validation selection, original 1280x720 image bytes, original four-class labels, and 42/9/9 game partition were reused. All 96 selected source/copy image-label pairs reverify; reserved-test media was never opened or hashed. Basketball/hoop box counts remain train 58/57 and validation 25/28. Player/referee labels remain included for training.

All fixed settings were retained: CPU FP32, four threads, imgsz704, batch2/nbs2, freeze10, three planned epochs, explicit AdamW constant lr0=0.0001, no warmup, no detection augmentation, one 300-second training subprocess cap. Source, recipe, saved initializer, deterministic state hashes, and real-input equivalence were predeclared in Paperclip before the corrected run. Runtime/Ultralytics and Matplotlib directories were precreated; no v2 workspace-root config fallback occurred.

## What completed and what failed

The subprocess exited with code 1 after **30.899 seconds**, within its 300-second cap. The actual-trainer initialization artifact was saved successfully. Training logged all 32 batches of epoch 1, with rounded running losses box=0.6929, cls=0.3967, dfl=0.9056. The per-step hook checked finite live parameters and unchanged frozen parameters without raising an error.

At `on_train_epoch_end`, line 192 of the frozen v2 script called `torch.isfinite(t.tloss)`. Installed trainer.py builds `tloss` as a dict of named losses; Torch raised `TypeError: isfinite(): argument 'input' (position 1) must be Tensor, not dict`. This was my audit callback's type assumption. The coordinator's warning about dictionary-valued head output was handled by recursive tensor flattening for equivalence, but I failed to check the separate epoch-loss representation before this run.

The installed training loop calls optimizer_step before each progress entry; accumulation is one, warmup is disabled, AMP scaling is disabled, and there was no recovery/skip. This reconstructs **32 optimizer updates** from the completed 32-batch log and control flow. The post-step counter itself was held in memory and was not flushed before the exception, so there is no durable direct counter artifact. `result.json` distinguishes that inference from a saved observation. The `optimizer_steps: 0` in the actual-trainer initialization artifact records its pre-training point, not the final run total.

No epoch reached its validation/save phase: `on_train_epoch_end` runs before those phases. No best/last checkpoint, training results CSV, final training-result artifact, finite-candidate check, or candidate validation exists. The in-memory trained weights were lost when the subprocess exited. The saved `init.pt` is the unchanged initializer and is not a trained candidate. There was no resume, automatic retry, third attempt, or sweep.

## Original-resolution baseline

The v2 shipped evaluation scored all 32 validation images exactly once. All 16 actual normalized input batches match the original attempt's baseline byte-for-byte, including names, shape, dtype, and tensor hashes. Scoring restricts both labels and predictions to basketball/hoop, with square 704x704 letterboxing, batch2, rect=False, confidence floor 0.001, NMS IoU 0.7, max_det=300, and no augmentation.

| Model | Class | Boxes | Precision | Recall | AP50 | AP50-95 |
|---|---|---:|---:|---:|---:|---:|
| Shipped | Basketball | 25 | 0.725349 | 0.739868 | 0.721266 | 0.393522 |
| Shipped | Hoop | 28 | 0.970829 | 0.964286 | 0.965000 | 0.675101 |
| Candidate | Basketball | N/A | N/A | N/A | N/A | N/A |
| Candidate | Hoop | N/A | N/A | N/A | N/A | N/A |

There is no candidate tensor hash set or matched before/after comparison. Precision/recall use the validator's best-F1 operating point. AP50 measures detection overlap at IoU 0.50; AP50-95 averages stricter thresholds. These development object metrics may overlap publisher training and say nothing about shot accuracy. No promotion is justified.

Exact next inference: the fused initialization obstacle is resolved for this local trainer path, including actual-trainer equivalence and optimization feasibility. The three-epoch accuracy hypothesis remains untested because the dictionary-valued loss audit aborted before checkpoint saving. Any future separately authorized run would first need a dictionary-aware loss audit and durable failure-path step accounting; this report does not authorize or create that run.

## Checks and artifact hashes

The final verification script checks source/data integrity, complete first-attempt preservation, actual-trainer identity, identical baseline batches, logged failure location, absence of a trained candidate, and the installed sources supporting the update-count reconstruction. Both new research/verification scripts parse. Library versions and source hashes are in `environment.json`; verification results are in `checks.json`. No application tests were run because application source is unchanged.

| Artifact | SHA-256 |
|---|---|
| Frozen v2 script, data/evidence copies | `3719302c94e8a58885a9c60390e12315afed8fa79379b686eda18e1993b362e5` |
| V2 recipe | `4bbf27c28367bc9145f4b36a7b2b4fe5438fecb3390e54fe024ab1f11d368f3f` |
| Saved initializer | `52d46efe42c9675071211a24ef7034f319ffad39e5538084919bb97ef5ddc508` |
| Deterministic initializer full-state hash | `0c6de3fc05a0e7abd6835a6d4260f8186864f04c70f31155ef67cf365bc958cc` |
| Fixed real input tensor hash | `996b3a9cce65eb0e1a909a54d45d9c5b27f3bd9fe4372a5a197660ce6f49a503` |
| Shipped checkpoint | `dfe3534d51bb21024d1a400c37f0c1fbf0c8b96ea9a56a5f3cb5454813bfd641` |
| Coordinator probe source, read only | `d891d2576992a7c5e195dbf8e00fd83941bcd2275dab1336e82430b866541c82` |
| Trained candidate | None produced |

`artifact-index.json` records paths, byte sizes, and SHA-256 hashes of v2 data/evidence and the v2 source, excluding the index and later handoff receipt. First-attempt hashes are preserved separately in `before.json`. No media is uploaded to Paperclip.

The commands used from the repository root were:

```powershell
$env:SystemRoot='C:/Windows'
$env:windir='C:/Windows'
$env:PYTHONDONTWRITEBYTECODE='1'
$py='data/production-clean-venv-2026-11-27/Scripts/python.exe'
& $py data/local-finetune-2026-11-28/experiment_v2.py prepare
# Hashes and exact initializer equivalence predeclared before:
& $py data/local-finetune-2026-11-28/experiment_v2.py run
& $py data/local-finetune-2026-11-28/v2/verify_artifacts.py
```

Outputs refuse overwrite; these commands record what happened and do not request another run. Return in_review for review of the complete failure evidence. Keep shipped weights unchanged.
