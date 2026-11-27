# COU-8: bounded acquisition-evidence fix; candidate promotion rejected

Date: 2026-11-27. This is development evidence, not game accuracy or release acceptance.

The experimental tracker now preserves an observed rim crossing that it previously
discarded while waiting to select a moving ball. On the original recovered
`threemiss` detections, its outcome changes from **unknown** (frames 148–160) to
**possible_miss**, with original start/crossing/end frames **135/137/140**
(4.5013/4.5680/4.6680 seconds). The original provisional label agrees. The default
baseline already handled this example; this fixes a candidate regression.

**Do not promote the candidate.** It still misses the reviewed shootout make and
the favorable recovered short make that the baseline recognizes. Complete
automatic attempts/makes/misses/FG% for moving-camera games remain unqualified.
No uploader labeling/correction step is required or proposed here.

## Change and limits

`candidate_tracker.py` retains at most 0.2 seconds of actual ball/hoop observations
per bounded track and emits them once when selection is confirmed. `shots.py`
consumes them only in experimental time-aware mode, when no previous or active
shot exists. It preserves each observation's hoop, source, identity and frame.
Relative frame offsets also work when the coordinator recreates a tracker after
a scene boundary. Predictions never become evidence. Existing gap, camera-jump,
identity, outcome and cooldown rules still apply. Warm-up cannot precede the
existing cooldown.

This uses the existing frame/FPS shot clock. It does not solve variable-frame-rate
timing, camera compensation, missed detections, replay duplication or offscreen
possessions. Buffering supplies earlier observed input, not newly detected balls.
The successful regression uses experimental `color_motion` observations whose
confidence is null; these are not model probabilities or independently verified
ball boxes.

No dependencies, weights, training, inference, shipped settings, contract or
pipeline edits were added by COU-8. The coordinator's concurrent scene detector,
pipeline and product changes were preserved. Historical replay deliberately
does not run that image scene detector: the inputs here are saved detections.

## Same-input results

Every row below uses the same saved detections for all five variants. Original
labels and old experiments were left untouched. Recovered logs are separate
inputs; no recovery is rerun. `candidate_before` uses both preserved source
snapshots; `tracker_only` and `shots_only` isolate the two changes; `candidate_after`
uses both changes. Baseline uses the old shot analyzer and is additionally compared
against the current legacy analyzer: full tracks, states and events are identical
on all six inputs.

Counts are **possible_make / possible_miss / unknown**, for the entire log, not
validated game totals. Temporal matching uses the original evaluator's crossing
frame (otherwise start frame); it does not establish correct ball identity.

| Input | Baseline counts | Candidate before | Candidate after | Original reviewed windows |
| --- | --- | --- | --- | --- |
| threemade model | 0/0/0 | 0/0/0 | 0/0/0 | Make 70–145 missed by all |
| threemiss model | 0/0/0 | 0/0/0 | 0/0/0 | Miss 98–170 missed by all |
| shootout model | 1/2/5 | 2/1/15 | 2/1/15 | Make 200–255 missed; miss 312–370 temporally matched, late |
| threemade recovered | 1/0/0 | 0/0/0 | 0/0/0 | Baseline make retained; candidate still fails |
| threemiss recovered | 0/1/0 | 0/0/1 | 0/1/0 | Candidate regression fixed; matches baseline frames 135/137/140 |
| shootout recovered | 1/2/5 | 2/1/15 | 2/1/15 | Same reviewed outcome limitations as model-only |

Both partial variants still return unknown on the recovered miss. No known
reviewed outcome gets worse versus the original candidate, but the existing
favorable-make regression **versus baseline remains**, so the requested
no-favorable-clip-regression criterion for candidate promotion is not met.
Outside the original windows, outcomes are unreviewed, not accuracy measurements.
In particular the shootout's 17 other candidate events cannot be declared correct
or false alarms. All candidate evidence, reasons, timestamps and unknowns are in
`verified/report.json` and the evidence archive, including both partial variants.

## Inspection of the two shootout failures

Inspected existing `first-shot.jpg` and `early-hoop.jpg`, as well as the original
short-miss close-up sheet; no new labels were inferred from filenames. These
remain assistant provisional development labels, not held-out annotation.

* Frames 200–255: nine frames contain a box in the diagnostic near-hoop region;
  no tracker selects it. First near-hoop model observation is frame 223, center
  (1032.33, 142.035), already below the detected hoop's top (132.44). The next is
  frame 232, also below. There is no observed above-to-below crossing for the
  current rule to recover. Loosening a rule cannot supply missing evidence.
* Frames 312–370: 30 frames contain a near-hoop box. Baseline first selects that
  region at 356; both candidates at 335, after the early contact/rebound seen in
  the provisional visual sequence. Their reported crossing is 367 (6.1167 s),
  and end is 375 (6.2500 s): this describes the later outside descent. The match
  to the broad miss window is not accurate rim-contact timing. Warm-up begins
  at 331 below the rim proxy, so it still cannot reconstruct initial contact.
* The raw short-clip logs have zero ball detections in the old core visibility
  intervals 118–132 (make) and 132–146 (miss). Candidate association cannot fix
  an absent box. The separately recovered observations have additional noise
  and association limits; on the make, the candidate never acquires the ball.

The region above is within two hoop widths horizontally and from three widths
above to two below the highest-confidence hoop's top. Counts describe location,
not box correctness. Per-window coordinates and selected-frame lists are saved.

## Owner target and next evidence

The owner specified aggregate visible attempts/made/missed/FG% from **moving-camera
match/game action**, without assumed per-player or two-versus-three-point stats.
The three development clips, their four broad attempt windows and experimental
color recovery cannot qualify that target. They do not test all panning, zoom,
cut, multiple-player/ball, offscreen-action or replay-duplication conditions.
The separate uploaded 64.67-second portrait NBA/TikTok montage reportedly has two
unknown baseline candidates; the coordinator owns that run and boundary evidence.
It has no complete developer shot annotation here and is not scored in this ablation.
The current 120-second/250-MiB limit is not full-match support.

Next: a developer annotation set of licensed moving-camera game segments, labeled
before predictions, with attempt/outcome times, camera/scene/replay boundaries,
offscreen/uncertain coverage and boxes around the missed rim sequences. Freeze
code/settings, hold out whole source games, and score once. QA owns availability,
licensing and representativeness research. The immediate model/data limitation
is missing observed shot balls at initial rim approach; the immediate candidate
limitation is its motion/acquisition and size gates on noisy recovered boxes.
This bounded fix does not justify removing either limitation by guessing totals.

Primary research lead read before implementation:
[NathanielRecto/Basketball-Shot-Tracker](https://github.com/NathanielRecto/Basketball-Shot-Tracker),
README evaluation/data-split and static-suppression/hoop-calibration sections,
accessed 2026-11-27. Its fixed-camera techniques and separation of development
and held-out results informed the investigation, not an accuracy claim for
CourtVision. No code, weights or data were imported. QA separately checks reuse
and licenses.

## Reproduction and checks

Actual cwd: `C:/dev/CourtVision`. Starting and replay HEAD:
`ea82dbff80c3948ffcd0c0f46b615ad55c81b008`. The checkout was already dirty and
concurrently shared. Only COU-8 files are included in its commit.

Initial candidate SHA256:
`d6dc94aff038edf54242243ab7bcdbdcb4ef53d1a789777700c5a8e1fad8ebaa`.
Initial shots SHA256:
`430557078cdf4f967a55a10d69e6a116d73e73be75c350f8d16817bbac7cd63e`.
Preserved snapshots are `candidate_before.py` and `shots_before.py`.
`provenance.json` and `verified/report.json` record full source/input hashes,
settings, FPS, dimensions, reviewed video checksums, cwd and HEAD. Data was found
under `cv/output` and the saved phone-staging job's `attempt-1/detections.jsonl`;
the latter was inventoried, not reprocessed or sent for cloud inference.

Run from the repo root; choose fresh output directories:

```powershell
.\.venv\Scripts\python.exe -m tools.accuracy_regression --snapshots docs/evidence/auto-accuracy-2026-11-27 --output docs/evidence/auto-accuracy-2026-11-27/regression-rerun
.\.venv\Scripts\python.exe -m tools.accuracy_replay --output docs/evidence/auto-accuracy-2026-11-27/replay-rerun --before docs/evidence/auto-accuracy-2026-11-27/candidate_before.py --shots-before docs/evidence/auto-accuracy-2026-11-27/shots_before.py
.\.venv\Scripts\python.exe -m unittest discover -s cv/tests -v
.\.venv\Scripts\python.exe -m tools.checks --report docs/evidence/auto-accuracy-2026-11-27/full-rerun.json
git -c safe.directory=C:/dev/CourtVision diff --check -- cv/src/candidate_tracker.py cv/src/shots.py
```

Executed results:

* Real saved regression: before and each isolated half fail by **outcome assertion**;
  both changes pass. No import-error substitute for a meaningful failure.
  `regression-final/results.json` and four logs contain exact results.
* Affected candidate/shot/acquisition tests: 28 passed.
* Full CV suite: 80 passed, 0 failures/errors, 1.443 s. Includes coordinator scene tests.
* Full offline suite in host runtime: 117 tests, **one failure**, no errors,
  19.916 s. Failure is coordinator-owned
  `tests.test_product.ProductTests.test_worker_rejects_new_source_job_until_restarted_before_inference`:
  current worker compares the submitted hash to the live hash but does not snapshot
  the worker's loaded source; the mocked analyze callback is incorrectly reached.
  No out-of-scope worker/test edit was made. Coordinator notified in Paperclip.
* Initial full-suite attempt in the default shell: 96 loaded tests, three import
  errors caused by Windows provider error 10106 in asyncio. Host rerun above
  distinguishes that environment failure from the actual worker test failure.
* Owned source diff whitespace check passed. No paid/cloud execution, staging
  restart, production deployment, training or dependency installation occurred.

Independent review: configured CourtVision QA stage. Review the patch, verify
archive hashes and rerun the commands against local videos/logs. This handoff is
for a bounded fix plus explicit negative findings, not overall automatic-statistics
release readiness. Full-suite failure remains visible for coordinator follow-up.
