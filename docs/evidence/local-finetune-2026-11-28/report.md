# Original-resolution shipped-detector fine-tuning attempt

Result: the single authorized training attempt failed before its first optimizer update. The shipped checkpoint is fused for inference, while the default trainer constructs an unfused network. Exact head preservation failed, so there is no candidate, no after-evaluation, and no fine-tuning improvement claim. Keep the shipped detector.

## Fixed protocol and data

Actual cwd was `C:/dev/CourtVision`; HEAD was and remains `fd61bf57626e67e6cac0daa9e8a96b577d150910`. `before.json` fingerprints 664 pre-existing source/evidence/model files. `checks.json` confirms all remain byte-identical, including completed [COU-14](/COU/issues/COU-14) evidence and coordinator/QA files. No product/runtime source changes, commits, installs, paid execution, private uploads, deployment, or promotion occurred.

The exact prepared-v2 selection was reused: 64 train and 32 validation images, all original 1280x720 publisher JPEG bytes. Each image and original four-class label was verified against the pinned source manifest before copying and again after the attempt. The deterministic 42/9/9 train/validation/reserved game partition is unchanged. Only selected train/validation source files were opened; reserved-test media was never opened or hashed. The data manifest records source paths, game IDs, image/label hashes, dimensions, and the full partition metadata.

| Split | Images | Basketball boxes | Hoop boxes | Player boxes | Referee boxes |
|---|---:|---:|---:|---:|---:|
| Train | 64 | 58 | 57 | 544 | 136 |
| Validation | 32 | 25 | 28 | 285 | 66 |

The recipe and exact script hash were posted to Paperclip before evaluation/training. Recipe: cached shipped E-BARD checkpoint; retain four class channels and original labels; CPU FP32, four Torch threads, imgsz704, batch2/nbs2, freeze first 10 layers, 3 epochs, AdamW constant lr=0.0001, weight decay=0.0005, no warmup or detection augmentations. Constant learning rate was explicitly chosen to keep this short conservative recipe easy to interpret. Planned updates: 96. There was one training subprocess with a hard 300-second timeout, no retry, and no sweep. Python 3.12.14, Ultralytics 8.4.164, Torch 2.15.0+cpu; see `environment.json`.

## Baseline evaluation and unavailable comparison

Shipped evaluation completed before training, on all 32 selected original-resolution validation images exactly once. Scoring used only publisher classes `[0,1]` (basketball, hoop), filtering both ground truth and predictions. It used square 704x704 letterboxing, batch2, rect=False, FP32 normalization, conf=0.001, NMS IoU=0.7, max_det=300, and no augmentation. All 16 ordered batch tensor hashes, filenames, shapes, and dtype are in `shipped.json`. Model inputs were finite. The same evaluator and settings were predeclared for the candidate, with an exact tensor-hash equality requirement.

| Model | Class | Boxes | Precision | Recall | AP50 | AP50-95 |
|---|---|---:|---:|---:|---:|---:|
| Shipped | Basketball | 25 | 0.725349 | 0.739868 | 0.721266 | 0.393522 |
| Shipped | Hoop | 28 | 0.970829 | 0.964286 | 0.965000 | 0.675101 |
| Candidate | Basketball | N/A | N/A | N/A | N/A | N/A |
| Candidate | Hoop | N/A | N/A | N/A | N/A | N/A |

Precision/recall use the validator's best-F1 operating point. AP50 measures box detection at IoU 0.50; AP50-95 averages stricter overlap thresholds. These are object metrics, not shot accuracy. There is no candidate input hash set, matched-input result, or before/after delta because training failed. Original publisher training may overlap this development corpus, so these numbers do not establish held-out generalization. The baseline differs from [COU-14](/COU/issues/COU-14) in both image detail and tensor size; it cannot isolate either factor's causal effect.

## Failure and read-only diagnosis

The training subprocess exited with code 1 after 14.363 seconds, well inside the cap. Its log reports `Transferred 70/355 items from pretrained weights` and warns that pretrained weights are fused for inference. The pre-optimization `on_train_start` check then raised `KeyError: 'cv2.0.0.bn.weight'` while comparing the newly constructed head to the shipped head. This is a failed layout assertion, not a successful retained-head training run.

Actual optimizer updates: **0**. No epoch completed, no training loss/finite-candidate result is available, and neither `best.pt` nor `results.csv` exists. The failure occurred before the training loop and before optimizer step-hook registration. `failure.json` and both console logs preserve the failure. No automatic retry or training repair was attempted.

Read-only model construction/loading in `diagnose-final.py` confirms:

- The shipped network is fused; the default training layout is unfused. Fusing folds normalization into convolutions for inference. Simply copying weights back into a newly built network does not reconstruct the same computation.
- The shipped state has 127 tensor entries; the new training layout has 355. Only 70 keys have compatible names/shapes, and all 70 transfer exactly.
- The final four-class output convolutions transfer exactly. However, the complete head does not: normalization tensors are absent from the shipped state, while fused convolution biases are absent from the default training layout. Missing/extra head keys are recorded in `diagnosis-final.json`.
- The source checkpoint is finite and unchanged. The diagnosis invokes no training, optimizer step, or additional evaluation.

`diagnosis.json` and `diagnose.py` preserve the initial diagnostic output. Its classifier-key selector also included intermediate branch-2 tensors, so its `final_classifier_tensors_retained` field was overly broad and false. The corrected selector in `diagnose-final.py` isolates the six final output weight/bias tensors; `diagnosis-final.json` is authoritative. This diagnostic correction did not change the frozen experiment script or run training again.

Exact next inference: direct default-trainer fine-tuning of this cached fused artifact does not satisfy the required preservation of the trained head. A compatible training initialization would have to demonstrate equivalent retained computation before any optimization result could test the fine-tuning hypothesis. This attempt provides no evidence for or against the benefit of fine-tuning. No follow-up task or new training run was created.

## Preservation, artifacts, and reproduction

Only the authorized data/evidence directories retain new files. The library initially fell back to a workspace-root `Ultralytics/` directory because the requested runtime parent did not exist; it generated settings and a font there. Those two generated files were relocated into `data/local-finetune-2026-11-28/runtime/Ultralytics/`, and the empty fallback directory was removed. No pre-existing file changed. The frozen source retains this behavior for an honest reproduction; precreating the runtime directory avoids the fallback. Process-local SystemRoot/windir were set to `C:/Windows`, and bytecode writes were disabled. No system configuration was changed.

Relevant checks: both research scripts parse; all 96 source/copy image-label pairs, frozen manifest, recipe-linked manifest, YAML, shipped checkpoint, and archived experiment script pass final integrity checks. All 664 pre-existing fingerprints match; no files remain added outside the owned directories. No application tests were run because no application source changed. The intended training/inference checks that require a candidate are explicitly unavailable.

| Artifact | SHA-256 |
|---|---|
| Frozen experiment script, both data and evidence copies | `b5f0a3b9fe1a1fc25b95528c72297f1cc7b7cbfd8d1dcb03af6dd53c5bd81548` |
| Recipe | `a5e1f02d448a32a5b916b19b16f6d1ecea3329adbf1d2bf021212236c8eee532` |
| Shipped checkpoint | `dfe3534d51bb21024d1a400c37f0c1fbf0c8b96ea9a56a5f3cb5454813bfd641` |
| Frozen prepared-v2 source manifest | `bf2b0a43fae7a0226c0ae58ce982241af12e650364221bc80d81d3abc3087fe4` |
| Corrected diagnostic script | `514a9c8731ab9b65663f529c5f86fa22d98ecd323799c56fc45bfebc424e27cc` |
| Candidate model | None produced |

`artifact-index.json` supplies paths, sizes, and SHA-256 values for every retained experiment data/evidence artifact except itself and the later Paperclip handoff receipt. It includes the full original image/label copies and logs. No original media is uploaded to Paperclip.

The commands used, from the repository root in PowerShell, were:

```powershell
$env:SystemRoot='C:/Windows'
$env:windir='C:/Windows'
$env:PYTHONDONTWRITEBYTECODE='1'
$py='data/production-clean-venv-2026-11-27/Scripts/python.exe'
& $py data/local-finetune-2026-11-28/experiment.py prepare
# Recipe/script hashes posted before this command:
& $py data/local-finetune-2026-11-28/experiment.py run
```

Existing outputs intentionally refuse overwrite. These commands document the attempt; they do not authorize another run. Return in_review for evidence review, with shipped weights unchanged and the training hypothesis unresolved.
