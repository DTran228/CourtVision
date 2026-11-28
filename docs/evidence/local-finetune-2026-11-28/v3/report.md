# Original-resolution fused fine-tuning: final coordinator attempt

The existing basketball checkpoint can be fine-tuned on this CPU while preserving
its exact initialization. The measured object results are mixed and do not support
promotion. Shipped weights and product inference behavior remain unchanged.

## Fixed experiment

- Same pinned 64 training / 32 development validation images as COU-16, using
  original 1280x720 bytes and original four-class labels. Reserved-test media is
  not used. This is not an independent held-out video benchmark; the publisher
  checkpoint may already have seen these source images.
- Initialize a deep copy of the existing fused DetectionModel. A small trainer
  override lives only in the ignored experiment script. No BatchNorm rebuild,
  new class head or production adapter is introduced.
- Full parameter state is identical before training. Six output tensors on two
  real images match exactly, maximum error 0, including after checkpoint reload
  and actual trainer setup. Four class meanings are retained.
- Three epochs, 704 pixels, batch/nbs=2, first ten layers frozen, AdamW learning
  rate 0.0001, four CPU threads and no augmentations. Data and hyperparameters
  are unchanged from the failed native attempts.
- The original attempt stopped at an initialization guard (14.36 seconds, zero
  updates). V2 passed initialization, completed one epoch, then failed because
  its monitoring callback expected a Tensor while the installed library returns
  a loss dictionary. Those failures remain in their original directories.
- V3 changes only loss-monitor normalization, output paths and the reduced
  240-second subprocess cap. No parameter sweep or automatic retry. The final
  subprocess completed in 94.38 seconds (model.train: 86.12 seconds); all three
  native training subprocesses together took about 139.64 seconds, below 300.

The predeclared recipe is `recipe.json`; exact executed source is
`experiment_v3.py` in this directory and
`data/local-finetune-2026-11-28/experiment_v3.py`. Preparation saved source,
initialization, data and model hashes before training. No installs, paid jobs,
private uploads, commits or deployment were performed.

## Results on the same 32 validation images

Both checkpoints received the same 16 normalized image batches, with identical
ordered filenames, tensor hashes and preprocessing, including the original
pre-correction baseline. Results are box metrics, not shot-outcome accuracy.
Precision/recall use each validator's best-F1 operating point.

| Model | Class | Precision | Recall | AP50 | AP50-95 |
|---|---|---:|---:|---:|---:|
| Shipped | Basketball | 0.7253 | 0.7399 | 0.7213 | 0.3935 |
| Candidate | Basketball | 0.6928 | 0.7200 | 0.7104 | 0.4127 |
| Shipped | Hoop | 0.9708 | 0.9643 | 0.9650 | 0.6751 |
| Candidate | Hoop | 0.9750 | 0.9643 | 0.9650 | 0.6504 |

All 96 optimizer updates were counted, 72 trainable tensors changed, frozen
parameters stayed unchanged and the checkpoint is finite. Training loss fell,
but that is not proof of better video analysis. Candidate checkpoint selection
used this small development validation set; no generalization claim follows.

## Evidence and next decision

- `initialization.json`, `actual-trainer-initialization.json`: initial equivalence.
- `training-result.json`, `subprocess.json`: updates, losses, finite weights, time.
- `shipped.json`, `candidate.json`: per-class metrics and actual input hashes.
- Recipe SHA-256: `f78e57c3a31f0e2502f93be3edf654ca4142cecd722855b648d9e8572e58dfd9`.
- Executed script SHA-256: `ced781096dad813a67d1c24bbe3c77383045c1fa6a6287d32c26ebda6158f1b9`.
- Candidate SHA-256: `d3b7e9367b8c5f0f0dd9609f0300d93de94a9acbc8142f47cd12a769bc33816a`.
- Shipped SHA-256: `dfe3534d51bb21024d1a400c37f0c1fbf0c8b96ea9a56a5f3cb5454813bfd641`.

The coordinator completed a separately bounded inference diagnostic on the
existing 23.47-second 1080p game file. Both models returned zero shot candidates;
the increased raw ball availability did not establish better shot analysis.
Both use the unchanged pipeline and settings; no sessions were written. This
reused footage has no independent exhaustive shot annotations. See
[video diagnostic and timeout limits](../../native-game-2026-11-28-report.md).
