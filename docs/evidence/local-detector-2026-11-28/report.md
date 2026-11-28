# Bounded two-class detector experiment, 2026-11-28

Outcome: real optimization succeeded within the fixed CPU budget, but this candidate underperformed the shipped E-BARD detector overall. Keep the shipped detector. No model was promoted.

## Checkout and ownership

Actual cwd: `C:/dev/CourtVision`. HEAD: `fd61bf57626e67e6cac0daa9e8a96b577d150910` (expected and unchanged). `before.json` records SHA-256 hashes of 520 pre-existing relevant/modified/untracked files, including the two owned code files and cached models. Only `tools/local_detector_pilot.py`, `tests/test_local_detector_pilot.py`, `data/local-training-2026-11-28/`, and this evidence directory were edited by this task. Concurrent changes to `cv/src/dataset.py`, `docs/AUTOMATIC_ANALYSIS.md`, and `docs/PROGRESS.md` were observed and preserved. No commits, installs, paid execution, private uploads, production changes, or new tasks.

## Protocol and implementation

The frozen prepared-v2 manifest is `bf2b0a43fae7a0226c0ae58ce982241af12e650364221bc80d81d3abc3087fe4`. Its 42/9/9 train/validation/reserved-test game partition and exact 64/32 pilot selection were retained. This experiment never opens reserved-test images, including for hashing. Original source images, source labels, frozen derivatives, transformed labels, and YAML are verified by hash. Unexpected dataset files and altered split assignments are refused. `two-class-manifest.json` preserves all 96 source/derivative/label hash records.

Publisher classes 0 basketball and 1 hoop keep their IDs and normalized box coordinates. Player/referee labels are removed. All selected images remain, with empty labels for negatives: train has 64 images, 3 negatives, 58 basketball and 57 hoop boxes; validation has 32 images, 3 negatives, 25 basketball and 28 hoop boxes. Images are byte-identical copies of frozen 320x240 derivatives, then letterboxed by the validator to 640x640. Upscaling cannot recover small-ball detail lost in the frozen derivatives.

The new detection head has two class outputs. Ultralytics derives it from cached YOLO11s with `nc=2`, transfers compatible COCO tensors, and freshly initializes incompatible classifier tensors. Class-name remapping is explicitly disabled: COCO class 0 (person) is never treated as basketball, and the sports-ball channel is not explicitly transplanted. This keeps initialization simple and reproducible.

The legacy pilot now explicitly uses `nbs=2`; the new experiment also uses batch=2/nbs=2, making gradient accumulation one batch. Accumulation means collecting several batches of gradients before an optimizer weight update; the old default nbs=64 allowed only one update per 64-image epoch. The new run counts actual AdamW steps with a post-step hook and checks that trainable parameters changed.

The predeclared recipe uses three epochs, 640 pixels, AdamW lr=0.001, seed=20261127, frozen first 10 layers, no warmup, no image augmentations, no workers, CPU FP32, four Torch threads, and a hard 300-second subprocess timeout including imports, training, validation, and saving. There was exactly one training run and no sweep. The recipe was saved and posted to Paperclip before training.

Training completed in 176.94 seconds inside model.train, with 96 actual optimizer updates, accumulation=1, head_nc=2, four observed Torch threads, and 151 changed trainable parameter tensors. The subprocess exited successfully before its 300-second timeout. Best checkpoint SHA-256: `ca89d0fc323460300c2369ab7d81bd448c260f02a66dfac7891aa4b635779145`.

## Matched validation comparison

Both saved checkpoints were evaluated on every declared validation image exactly once. All 16 two-image batches have identical ordered filenames, dimensions, and SHA-256 hashes of actual normalized float32 model-input tensors. Both use 640x640 square letterboxing, batch=2, rect=False, no augmentation, confidence floor=0.001, NMS IoU=0.7, max_det=300, and predictions restricted to classes 0/1. `comparison.json` records complete per-class metrics and input hashes.

| Model | Class | Boxes | Precision | Recall | AP50 | AP50-95 |
|---|---|---:|---:|---:|---:|---:|
| shipped | basketball | 25 | 0.5942 | 0.4689 | 0.5738 | 0.1638 |
| shipped | hoop | 28 | 0.9673 | 0.9643 | 0.9650 | 0.4767 |
| candidate | basketball | 25 | 0.4704 | 0.5200 | 0.4689 | 0.2106 |
| candidate | hoop | 28 | 0.9107 | 0.8214 | 0.9130 | 0.4191 |

Aggregate mAP50: shipped 0.7694, candidate 0.6910. Aggregate mAP50-95: shipped 0.3203, candidate 0.3149. Basketball AP50-95 improved by 0.0468, while basketball AP50 fell by 0.1048 and hoop AP50-95 fell by 0.0576. These mixed results do not support promotion. Precision/recall are at the validator best-F1 operating point, which can differ between models; AP50 measures box detection at IoU 0.50, while AP50-95 averages stricter overlap thresholds. These are object metrics, not shot accuracy.

This is a small development comparison. Candidate checkpoint selection used validation metrics over the three epochs. The shipped publisher model may already have seen publisher images during its original training; its training-image provenance has not been established here. Neither the preserved candidate game split nor this comparison establishes clean held-out generalization for that baseline. Whole-game attempts, outcomes, moving-camera tracking, and owner footage remain unqualified. Reserved-test evaluation remains untouched.

## Checks, reporting repair, and reproduction

Ten targeted unittest tests pass: deterministic game partition; invalid labels; archive path escape; existing-directory preservation; train/validation/reserved isolation; two-class remapping and retained negatives; source, image, label, YAML, manifest, and unexpected-file tamper refusal; NumPy metric serialization; no partial artifact on serialization failure. Final checks additionally rehashed all 96 selected source/label pairs, both cached models, candidate checkpoint, frozen manifest, recipe, and model inputs. AST parsing and trailing whitespace checks pass. See `tests.log` and `checks.json`.

The first comparison completed inference but failed while serializing NumPy integer counts. Its console and partial output are retained explicitly as failed artifacts. The report writer now normalizes metric scalars and serializes before creating a file. Only comparison was rerun. `utility-at-training.py` is the exact original training source; `reporting-fix.diff` shows subsequent reporting/verification fixes. `--training-utility` permits a reporting rerun against that archived, recipe-hash-checked source; training still refuses a changed utility. The original recipe and checkpoint hashes remain unchanged.

The existing clean CPU environment is Python 3.12.14 / Ultralytics 8.4.164 / Torch 2.15.0+cpu; complete versions are in `environment.json`. The shell lacked SystemRoot/windir, causing Windows networking imports to fail. Set both to C:/Windows only for these processes; no system configuration was changed. Git commands used per-command `-c safe.directory=C:/dev/CourtVision` for the existing owner mismatch.

Run from C:/dev/CourtVision in PowerShell. Existing experiment output paths intentionally refuse overwrite. For a future separately authorized training run, select fresh data/output/recipe paths; the following records the commands used here, not a request for another run.

```powershell
$env:SystemRoot='C:\Windows'
$env:windir='C:\Windows'
$py = "data/production-clean-venv-2026-11-27/Scripts/python.exe"
& $py -m unittest tests.test_local_detector_pilot -v
& $py tools/local_detector_pilot.py build-two data/local-training-2026-11-27/prepared-v2 data/local-training-2026-11-28/two-class
& $py tools/local_detector_pilot.py declare-two data/local-training-2026-11-28/two-class docs/evidence/local-detector-2026-11-28/recipe.json data/local-training-2026-11-28/pilot-two
& $py tools/local_detector_pilot.py train-two data/local-training-2026-11-28/two-class docs/evidence/local-detector-2026-11-28/recipe.json
& $py tools/local_detector_pilot.py compare-two data/local-training-2026-11-28/two-class docs/evidence/local-detector-2026-11-28/recipe.json docs/evidence/local-detector-2026-11-28/comparison.json --training-utility docs/evidence/local-detector-2026-11-28/utility-at-training.py
```

## Artifact hashes and handoff

Exact file paths and SHA-256 values are in `artifact-index.json`; it includes the owned code/tests, every dated data file, and every evidence file except the index itself. Source and transformed label hashes are also recorded per image in the manifest. Key hashes:

| Artifact | SHA-256 |
|---|---|
| `tools/local_detector_pilot.py` | `7dfdef243bc785ba22600f465c41a09f02e28605016bf685e13def03b8b806dc` |
| `tests/test_local_detector_pilot.py` | `8c55ad1d9173f3c833da662d388c0a461ec2c8b3c1ecf55ce21e660d6105cb27` |
| `docs/evidence/local-detector-2026-11-28/utility-at-training.py` | `fa328a75245f6cc30c94a8d70af84ca46ca5754461be934bc251290d37993ef4` |
| `docs/evidence/local-detector-2026-11-28/recipe.json` | `0401b116d14ebbafab44393ed067564ed2246c38b40436e2b6f1ec484a2fc289` |
| `docs/evidence/local-detector-2026-11-28/comparison.json` | `847f079e6d1a8c7e5a76f924ddfcb16a548750f5297ecc537ef43396f23114ff` |
| `data/local-training-2026-11-28/two-class/manifest.json` | `76bcccac6f99f6ebdcb749a3d910bfab2694d18206f1e632d290b540cb6f3cad` |
| `data/local-training-2026-11-28/pilot-two/weights/best.pt` | `ca89d0fc323460300c2369ab7d81bd448c260f02a66dfac7891aa4b635779145` |
| `cv/models/ebard-yolov8n.pt` | `dfe3534d51bb21024d1a400c37f0c1fbf0c8b96ea9a56a5f3cb5454813bfd641` |

Hand back for review of experiment completeness and evidence. Keep shipped weights and automatic-analysis behavior unchanged. The coordinator owns the dataset evaluator and docs/AUTOMATIC_ANALYSIS.md; no QA/dependency issue was created.
