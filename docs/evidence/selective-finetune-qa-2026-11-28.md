# COU-17 independent final fused experiment QA

Verdict: final v3 evidence is reproducible; no new implementation defect found in this scope. Results are mixed and do not support promotion. Keep the shipped model. This review does not qualify game statistics.

## Independently executed checks

Actual cwd was `C:\dev\CourtVision`; HEAD was `fd61bf57626e67e6cac0daa9e8a96b577d150910`. Git reads used command-scoped `-c safe.directory=C:/dev/CourtVision`; no Git configuration was changed.

The audit matched all 664 files recorded in v3 `before.json`, with zero changed/missing files at initial audit. All 241 separately preserved earlier/coordinator artifacts matched. Relevant dirty source hashes matched `selective-analysis-final-source-2026-11-28.json`. The combined `cv/src/*.py` hash matched the recorded **141-test pass**, `34f5dd6ded0b53517c88148a89458a4b0e8b589083ca3c2c92708aba16fc9a0d`. That suite result is inherited evidence; QA did not repeat the broad suite. Product files were rechecked after validation with no changes.

Using the existing clean CPU environment (Python 3.12.14, torch 2.15.0+cpu, Ultralytics 8.4.164), QA independently:

- Matched executed/copied v3 script, base script, recipe, initialization report/checkpoint, shipped/candidate checkpoint, data YAML and manifest hashes. Checked every selected image/label against both its manifest hash and original prepared source bytes: 64 training and 32 validation images. Group assignments match; reserved test is excluded.
- Loaded shipped and initialization checkpoints, confirmed all state tensors exactly equal, retained four classes and fused architecture, and recomputed six output tensors on the two recorded actual images. Maximum output error **0**; the preprocessed sample hash also matched.
- Recomputed candidate validation on exactly the same 32 images: CPU, four threads, 704 square letterbox, batch 2, float32, no augmentation, confidence 0.001, NMS IoU 0.7, max 300 detections, basketball/hoop classes and matching label filtering. All **16 batch records**, including tensor hashes, matched the original shipped and v3 shipped/candidate evidence. All per-class values matched to **nine decimal places**, absolute error **0**, within tolerance 1e-6. Confirmed run completed in 24.66 seconds.

Reproduction from repository root:

```powershell
& 'C:/dev/CourtVision/data/production-clean-venv-2026-11-27/Scripts/python.exe' -B data/selective-finetune-qa-2026-11-28/verify.py
```

Use a fresh validation output name when rerunning, since the script requires a new output directory. QA script and machine-readable outputs are under ignored `data/selective-finetune-qa-2026-11-28/` (`audit-before.json`, `result.json`). Initial QA assertion/serialization mistakes were corrected only there. The first full validation passed comparisons but failed JSON serialization; the confirmed rerun exited 0. Ultralytics initially fell back to a root settings directory and downloaded its Arial font; these QA-created files were moved into the ignored QA runtime directory and the empty fallback directory removed. No packages were installed.

## Recorded execution evidence and source inspection

The root-owned v3 result records **96 optimizer steps**, three finite epoch-loss records, 72 changed trainable tensors, four CPU threads, four head classes and a finite checkpoint. Training measured 86.12 seconds internally; the subprocess receipt reports exit 0 in **94.38 seconds**, below the **240-second cap**. QA did not run or retry training.

Source inspection confirms a deep copy preserves the fused network without rebuilding BatchNorm or remapping classes. Trainer-start assertions check exact initialization, first ten layers frozen, remaining parameters trainable except fixed DFL; per-step assertions check frozen parameters remain unchanged and weights stay finite. These in-training checks are recorded execution evidence, not independently observed optimizer updates. QA independently verified checkpoint initialization and validation, not a second training trajectory.

The v2/v3 diff changes loss monitoring to iterate dictionary values (or the existing tensor sequence), normalize each loss to float and reject nonfinite values. Other changes isolate v3 evidence paths and shorten the cap. Recipe arguments match v2 except the output project path: three epochs, AdamW 0.0001, no warmup/augmentations, freeze=10, batch/nbs=2. Source uses `subprocess.run(timeout=240)` with no automatic retry. Successful completion verifies the actual elapsed bound; forced-timeout behavior was not exercised.

Earlier native attempts remain preserved: initialization guard failure at **14.36 s**, zero steps, and v2 monitoring failure at **30.90 s**. Neither is a measured model-quality failure.

## Measured comparison and limits

| Class/model | Precision | Recall | AP50 | AP50–95 |
|---|---:|---:|---:|---:|
| Basketball shipped | 0.725349171 | 0.739868350 | 0.721265685 | 0.393522271 |
| Basketball candidate | 0.692791223 | 0.720000000 | 0.710370394 | 0.412659578 |
| Hoop shipped | 0.970829444 | 0.964285714 | 0.965000000 | 0.675101322 |
| Hoop candidate | 0.974999573 | 0.964285714 | 0.965000000 | 0.650395067 |

Basketball AP50–95 gains 0.019137307, while precision, recall and AP50 decline. Hoop AP50–95 declines 0.024706255. These are verified development tradeoffs, not an implementation defect or a reliable improvement. Precision/recall use the validator's best-F1 operating point; AP50–95 averages box matching over stricter overlap thresholds. Internal four-class training metrics differ from this matched two-class evaluation and must not substitute for it.

The coordinator's v3 report explicitly states that original publisher training may overlap these images and checkpoint selection reused this small development validation set. Local group separation and reserved-test exclusion do not establish independence from publisher training. No held-out generalization or shot-outcome accuracy follows. Any paired native-video candidates/availability on reused, non-exhaustively annotated footage are unqualified diagnostic estimates; that diagnostic was not independently rerun here.

Verified shipped SHA-256: `dfe3534d51bb21024d1a400c37f0c1fbf0c8b96ea9a56a5f3cb5454813bfd641`.
Candidate: `d3b7e9367b8c5f0f0dd9609f0300d93de94a9acbc8142f47cd12a769bc33816a`.
Recipe: `f78e57c3a31f0e2502f93be3edf654ca4142cecd722855b648d9e8572e58dfd9`.

No product edits, commits, deployments, paid execution, private uploads, or training were performed. The only persistent QA additions are this report and ignored QA outputs.
