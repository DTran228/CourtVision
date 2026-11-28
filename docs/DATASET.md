# Dataset contract v1

JSONL: one object per video, with `schema_version: 1`, `video_sha256`,
`recording_session_id`, `split` (dev/test), `duration_seconds`, `reviewer`,
`review_status` (human_reviewed/provisional/pending), `fully_reviewed` (boolean),
`reviewed_intervals` ([[start,end], ...] in source seconds), and `attempts`.
Each attempt has `id`, `contact_window` ([earliest,latest] seconds at rim approach),
`outcome` (made/missed/unknown), `visibility_tags`, and `occlusion_tags` (lists).
Keep a dataset version in the filename; never edit a frozen test version after tuning.

`recording_session_id` groups every crop from the original recording. No recording
session can appear in both splits. Do not infer sessions from neighboring filenames:
the recorder must confirm provenance. Existing AI reviews remain provisional dev
artifacts, unchanged; they do not become human labels by conversion.

Fully reviewed negatives use an empty attempts list and [[0,duration]]. Partial
reviews support metrics only inside explicit intervals. Whole-clip FP/min requires
full review. Unknown outcomes count in all-attempt denominators and confusion;
known-outcome coverage is reported separately. No unknown-to-miss conversion.

Matching rule frozen before test evaluation: greedily match nearest contact-window
distance (then midpoint distance, then input order), within 0.15 seconds; each
prediction and attempt used once. Duplicate predictions become false positives;
unmatched labels become false negatives. Timestamp error is both distance to the
window and distance to its midpoint (the midpoint is not precise ground truth).

Run from repository root:
```powershell
.\.venv\Scripts\python.exe -m cv.src.dataset --labels data/labels-v1.jsonl --predictions data/run/result.json --split dev --output data/eval-v1.json
```
The command refuses existing output and nonhuman labels unless
`--allow-provisional` is explicitly supplied for development. For frame-level
association review use video hash, frame number, expected_detection_id and
selected_detection_id with `track_selection_accuracy()`; manually identify the
active ball, never treat any observed track as correct automatically.

Collection needed: start with 30–50 human-reviewed attempts across confirmed
recording sessions; expansion goal 150–300 attempts and at least six sessions,
including held-out sessions and negatives. These are goals, not collected counts.
Current repo has no human-reviewed held-out set. Reserve it before parameter tuning.

## Selective automatic analysis: development milestone (2026-11-28)

Initial scope is wide sideline game footage with moderate camera pan/zoom,
processed offline on the owner's CPU. This milestone allows unresolved outcomes;
it does not qualify full-game statistics or arbitrary handheld footage.

The existing scorer now reports these separately, without changing the frozen
0.15-second one-to-one matching rule:

- `recall`: matched attempts / all labeled attempts, including unknown outcomes.
  An unknown prediction can find an attempt, but cannot establish its outcome.
- `verified_resolved_precision`: correctly matched made/missed decisions / all
  made/missed predictions inside reviewed intervals. Confident duplicate and
  phantom shots remain in the denominator. Decisions on unknown ground truth
  remain unverified, counted explicitly as `unverifiable_resolved_predictions`;
  they are not silently treated as correct or described as proven wrong.
- `resolved_attempt_coverage`: matched made/missed predictions / all labeled
  attempts. This measures how many attempts receive a decision, not its accuracy.
- `prediction_resolution_rate`: made/missed predictions / all predictions. This
  alone is insufficient: an empty output or many missed attempts cannot pass.
- `reviewed_fraction`: labeled time / supplied clip duration. This describes
  annotation completeness, **not** algorithm visibility or footage coverage.

Proposed development thresholds: recall >=90% on the independently annotated,
fully inventoried supported-footage subset, verified resolved precision >=95%,
with resolved coverage, false positives, unknowns and results on difficult footage
published alongside. Do not exclude a difficult phase after seeing predictions.
Do not declare success from a tiny sample, provisional labels or these thresholds
alone. The broader release targets in AUTOMATIC_ANALYSIS.md remain unpassed.

Record camera pans, zooms, cuts, occlusions and out-of-frame evidence in the
existing `visibility_tags` / `occlusion_tags`; no new annotation service is needed.
All attempts that can be inventoried stay in labels, even if outcome is unknown.
Unreviewed time is not an algorithm failure detector. If no one can establish how
many attempts occurred offscreen, do not label it as a known zero-attempt segment
or claim complete attempt coverage. A replay needs a documented unique-play
decision before its labels can be used to qualify unique game totals.

Developer/independent annotation is an evaluation task. Uploaders are not asked to
label videos. Existing assistant labels stay provisional; publisher clip classes
do not automatically become timestamped, exhaustive attempt annotations.
