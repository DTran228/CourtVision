# COU-8 independent QA — bounded change approved

Reviewed 2026-11-27 in C:/dev/CourtVision at HEAD fd61bf57626e67e6cac0daa9e8a96b577d150910. Product source was read-only; existing owner changes were preserved. This approves the experimental acquisition-evidence fix and its explicit negative result, not candidate promotion or automatic game-statistics release. No new blocking defect found in the bounded patch.

## Executed checks

- Downloaded the submitted Paperclip attachment independently: 1,243,467 bytes, SHA256 c4edfb675c801387b0a6e37937a7aef6079a21fbe52a0d700f1d3967d574aca0. All 95 manifest members match their byte lengths and hashes.
- Reran tools.accuracy_regression with the preserved snapshots. Before, tracker-only and shots-only each fail the outcome assertion with zero errors; after passes with possible_miss frames 135/137/140. This demonstrates a real saved-input regression repair, not general accuracy.
- Reran tools.accuracy_replay against all six unchanged local inputs and original video/label hashes. All run objects are exactly equal to submitted verified/report.json, including all five variants, full-output hashes, events, timestamps, unknowns and diagnostics. Baseline equality checks pass on all six inputs.
- CV unittest discovery: 80 passed. Full offline suite through host runtime: 119 passed, zero failures/errors, 17.9 seconds. The default shell instead reports 97 tests, one failure and three networking/asyncio import errors; retained separately and not substituted for the host result. The submitted earlier 117-test worker failure is historical: the coordinator's current worker guard passes.
- Independent integration probe: original threemiss.mp4 is rejected by product media admission as variable-frame-rate/nonzero-start. Preserved rejected output. After local CFR conversion to 30fps, injected the same saved detections into the actual decoding/scene/pipeline path without model inference or recovery rerun. One missed event results. Every evidence center/source/hoop/timestamp resolves to detections.jsonl at its stated frame. Frames 135/137 lack an observed selected track, corroborating the old reference problem; the coordinator's current detections.jsonl references resolve correctly. No claim of original-media upload acceptance or detector accuracy follows.
- Source hashes were stable during integration; exact candidate/shots hashes equal submission. Coordinator pipeline/worker changes are outside fd61bf5 and separately fingerprinted in verification.json. Combined pipeline code hash: 1b851ba92c3a823afcdb7e97148e4cb6c45fef24de7b605b4e2bddcc0e311a4e. Owned-source whitespace check passes. Baseline remains the default; recovery remains false.

## Findings and scope

1. **P1 — Candidate promotion remains rejected (execution).** Recovered threemade baseline has one possible_make; candidate after has zero events. The reviewed shootout make at frames 200–255 is still missed. Rerun replay and inspect those input variants. This is an existing candidate limitation explicitly disclosed, not a new warm-up regression. The task permits a bounded negative outcome rather than promotion.
2. **P2 — Broad-window match conceals late contact timing (execution).** Shootout candidate crossing is frame 367, end 375; it temporally matches the broad 312–370 miss window. Near-hoop selected observations begin at 335, with warm-up from 331 already below the rim proxy. Saved-input evidence confirms these timings; interpreting the earlier visual contact remains the original provisional reviewer observation, not newly established ground truth. No precise contact-accuracy claim is justified.
3. **P1 — Moving-camera game reliability unqualified (inventory/source inference).** Six runs reuse three development clips and four provisional attempt windows. They do not establish complete labeled game coverage across pans, zooms, cuts, replay duplication, multiple players/balls or offscreen possessions. Missing initial-approach detections cannot be recovered by association rules. The existing 120s/250MiB limit is not full-match support. No held-out game accuracy denominator was executed.
4. **P2 — Historical clips are not product admission evidence (execution).** Direct original short-miss pipeline call raises the CFR/nonzero-start ValueError. The successful historical replay uses frame/FPS; the derivative integration test checks artifact provenance only. Keep that distinction in future acceptance reports.

The prior data research report remains separate. Basketball-51 is an available moving-game development lead with clip-level labels only; NSVA's placeholder sample is excluded from every accuracy denominator. Dataset licensing statements do not establish underlying media rights or temporal annotation quality. No new dataset retrieval or uploader labeling was required for this review.

## Owner interpretation

Warm-up buffering keeps a short history of observed positions while the experimental tracker decides which moving ball to follow. Replaying that history lets the shot rule see a crossing that happened before selection. It does not create missing detections, validate noisy color-motion boxes, identify real baskets, stabilize a moving camera or deduplicate replays. The bounded implementation uses existing structures and adds no dependencies; baseline behavior stays unchanged.

Next accuracy work needs developer-reviewed, legally usable moving-game segments, complete time coverage and whole-game held-out splits. Keep unknowns, missing attempts and duplicates in denominators. The uploader should not have to label or correct footage. No production deployment, paid Modal execution, external messaging, training, staging restart or footage upload occurred.

## Reproduction

Run from repository root with fresh output paths:

```powershell
.\.venv\Scripts\python.exe -m tools.accuracy_regression --snapshots docs/evidence/auto-accuracy-2026-11-27 --output <new-regression-dir>
.\.venv\Scripts\python.exe -m tools.accuracy_replay --output <new-replay-dir> --before docs/evidence/auto-accuracy-2026-11-27/candidate_before.py --shots-before docs/evidence/auto-accuracy-2026-11-27/shots_before.py
.\.venv\Scripts\python.exe -m unittest discover -s cv/tests -v
.\.venv\Scripts\python.exe -m tools.checks --report <new-checks.json>
```

verify.py records the independent verification procedure. Its output paths must be fresh; preserve prior runs. Host execution was needed for the full suite because the default shell runtime cannot initialize Windows socket providers. Logs, regression outcomes, verification.json and the replay report are retained alongside this report. Two failed QA probe setup attempts (runpy invocation and PyAV frame timebase) were corrected before the successful integration check; neither was counted as a product finding. The evidence handoff excludes all video files.
