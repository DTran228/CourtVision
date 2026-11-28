# Automatic analysis for moving-camera games

The owner's target is upload-only analysis of game footage: find the real shot
attempts, classify outcomes, and return trustworthy statistics without asking the
uploader to correct predictions. This supersedes the mandatory review workflow.
**The current model does not meet that target.** Work below is an intermediate
implementation and evaluation foundation, not an accuracy-qualified release.

## Current behavior

Upload/history opens a read-only automatic report. Original automatic candidates,
unknown outcomes and timestamped playback are available immediately after the job
finishes. Corrections remain optional and never qualify the automatic model.
No review PATCH is sent just by opening the report.

The API adds `automatic_analysis` to session/history responses without changing
stored results or review revisions. It reports `not_qualified`,
`requires_user_review: false` and `final_statistics: null`. This is intentionally
an unavailable final result, not a hidden manual-review requirement or a promise
that processing success establishes accuracy. Legacy `review_summary.fg_percent`
remains for compatibility; optional corrections label it **reviewed shot success**.
The model does not distinguish field goals from free throws, so that legacy rate
must not be presented as an official game FG%.

Uploads are still limited to CFR, zero-start video, 120 seconds, 250 MiB and 1080p.
A highlight montage is not a complete game and can contain different games,
omitted attempts and repeated plays. This implementation does not produce team,
player, 2/3-point or full-match totals.

## Bounded algorithm change

`cv/src/scenes.py` compares small frame thumbnails using both color-distribution
change and pixel change. A suspected cut's first frame is withheld from shot
evidence. The next frame distinguishes a persistent change from a one-frame
flash. A confirmed cut closes any active shot as unknown, then resets tracking,
shot and optional recovery state. Event IDs remain unique between scenes.

`scenes.jsonl`, event scene IDs and `scene_analysis` make this inspectable. This is
an explicit heuristic: it misses some same-court cuts and may flag sustained
flashes. Its scene count is not ground truth. It provides neither camera
stabilization nor replay deduplication, and does not establish shot recall.

A regression with a real encoded synthetic video reproduced a false make when
plausible detector boxes straddled an unrelated picture cut. The guarded pipeline
returns unknown instead. Separate cases exercise pans, small changes and flashes.
Synthetic fixtures verify behavior, never basketball accuracy.

The worker now rejects jobs after its loaded source changes until it is restarted.
The pipeline also compares source hashes before/after analysis and refuses to
publish a complete result if they differ. Event evidence links resolve to raw
observed detections, including acquisition points before a selected track existed.
These guards protect provenance during development; they do not certify outcomes.

## Executed development evidence

- Owner-uploaded video: 64.67 seconds, 1,940 frames, 576x768; visually sampled as a
  moving-camera NBA montage with several games and an end card. Original default
  result: two candidates, both unknown. Replaying identical saved detections with
  scene handling still yields two unknowns and four detected cut boundaries.
  There is no accuracy-improvement claim. Private frames/videos remain local and
  ignored; generated QA MP4 derivatives are also excluded from Git. Only
  metadata/hashes belong in tracked evidence.
- `tools.replay_video` binds saved inference to video/model/result/detection
  hashes, manifest completeness, frame count and timestamps. It performs no new
  inference. Recovery-augmented runs are rejected to avoid applying recovery twice.
- A 1280-pixel owner-video diagnostic was interrupted when concurrent development
  changed source; its partial output is excluded from qualification.
- [NSVA](https://github.com/jackwu502/NSVA), pinned at
  `cf93ad95b4f1be7e13c2db8802243acb4f73f37c`, provides research metadata and
  downloader URLs. One probed event (`0021800110-7`) returned HTTP 200 and a valid
  MP4, but visual inspection showed only **VIDEO NOT AVAILABLE**. Its zero-event
  runs are excluded from every accuracy denominator. Captions do not prove that
  downloaded media still matches an event. NSVA's stated terms include CC BY-NC.
- [Basketball-51](https://www.kaggle.com/datasets/sarbagyashakya/basketball-51-dataset)
  metadata reports version 1 / Apache 2.0. A single 637,758-byte file,
  `Basketball_51 dataset/2p0/2p0_v108_000437_x264.mp4`, downloaded individually
  without credentials and was visually checked as actual moving-camera footage.
  It decodes 146 frames at 23.976 FPS, 320x240. The publisher class is `2p0` (a
  missed two-point shot). Default 704 and experimental 1280 processing both found
  zero candidates. At 704 there were ball detections in 14 frames and hoop
  detections in 48; at 1280, 40 ball frames but zero hoop frames. These presence
  counts are not detection accuracy. The larger setting is **not promoted**.
  This is one development probe with a clip-level label, not a CourtVision
  contact-window annotation, a session-held-out test or a whole-game benchmark.

## Conditions before reliable automatic statistics

### Current intermediate target (2026-11-28)

The next milestone is selective automatic analysis: reliable decisions for clear
shots, unresolved outcomes with reasons, and explicit gaps when footage cannot
be analyzed. No mandatory uploader corrections. Start with wide sideline footage
and moderate pan/zoom, offline on the existing CPU with no paid services.

Follow the existing detector -> tracker -> shot analyzer -> report path:

1. Inventory and hash existing media/labels; reserve original game/session groups
   before tuning. The 12 reused Basketball-51 development clips are not a fresh
   held-out benchmark. Confirm provenance rather than guessing from filenames.
2. Improve ball/hoop detection with the cached data and a bounded two-class CPU
   experiment. Compare per-class results with the unchanged shipped detector on
   the same development validation images. Object recall is not shot recall.
3. Only after localization is usable, measure camera compensation and rim-centered
   crops within the existing tracking path. Reset at cuts; do not join unrelated
   frames or treat estimated ball positions as observed evidence.
4. Detect attempts separately from outcomes. Examine before/during/after evidence;
   abstain when decisive evidence is missing. Add a temporal model only if a
   measured error inventory justifies it.
5. Distinguish unresolved detected attempts from time that cannot be analyzed.
   Validate replay deduplication and free-throw separation before unique totals
   or FG%. Never turn no detected attempt into proof of no actual attempt.
6. Run the fixed evaluator on untouched games. Initial development aims are >=90%
   attempt recall on supported observable footage and >=95% verified precision
   of resolved decisions; also report decision coverage, unknowns and false
   positives. These are proposed thresholds, not current measured performance.

Reuse the dataset contract/scorer in [DATASET.md](DATASET.md); no new service,
queue, player identification or paid inference is required for this milestone.
The current report remains `not_qualified` until actual video evidence supports a
new status. The more demanding final-statistics criteria below are retained for
later release qualification, not represented as this intermediate milestone.

First executed increment: the existing evaluator now separates attempt recall,
verified precision over resolved decisions, resolved-attempt coverage and labeled
time coverage. Confident duplicate/phantom shots cannot disappear from the resolved
precision denominator. QA found a non-boolean annotation-flag validation gap; it
was fixed with a regression. The clean CPU offline suite passed 141 tests; these
are engineering checks, not basketball accuracy measurements.

The [bounded two-class CPU experiment](evidence/local-detector-2026-11-28/report.md)
completed 96 optimizer updates in 176.94 seconds. On the same 32 development
validation images, ball AP50 dropped from 0.574 to 0.469 and hoop AP50 from 0.965
to 0.913. Keep the shipped detector. The small frozen 320x240 training derivatives
lose small-ball detail; enlarging them to the model input size cannot restore it.
The shipped publisher model may already have seen those images, so this is not a
clean unseen-game comparison. Neither model was qualified for video shot outcomes.

Next detector work should preserve original source resolution and useful pretrained
ball/rim knowledge, then use a separately declared CPU budget and identical
validation inputs. Do not add camera/shot rules to compensate for boxes known to
be on crowd or broadcast logos. Timestamped complete attempt annotations and
confirmed original-session provenance remain necessary for video qualification.

That original-resolution follow-up has now been executed: a deep-copy trainer
preserved the fused shipped model exactly before 96 updates on the CPU. Its
[matched development comparison](evidence/local-finetune-2026-11-28/v3/report.md)
is still mixed: basketball AP50-95 0.394 -> 0.413, but basketball AP50 and hoop
AP50-95 declined. Independent QA reproduced all class metrics to nine decimals.
Keep shipped weights. On the existing 23.47-second game file both models produced
zero candidates; extra predicted ball boxes did not create a valid shot path.
See [video evidence and next localization audit](evidence/native-game-2026-11-28-report.md).
The actual remaining work is the rim-phase localization/temporal audit and an
independent complete video benchmark, not another unmeasured default change.

### Existing evidence and later release qualification

Current integration checks: independent Paperclip QA ran 119 offline tests and
approved the bounded COU-8 acquisition fix while rejecting tracker promotion.
The coordinator then passed 33 affected tests in the pinned clean CPU environment,
9 source-level mobile regressions, TypeScript checking, iOS/Android Hermes exports,
and a separate API/worker/real-model smoke with persisted review across API restart.
See `docs/evidence/qa-cou8-2026-11-27/` and the automatic-analysis evidence files.
These checks are engineering evidence, not a game accuracy result or native
acceptance of the new report screen. A smoke timeout across a long host interruption
and an interrupted 1280 diagnostic remain recorded as failed/incomplete evidence.

Annotation belongs to product development and independent evaluation; it must
not become a required task for each uploader. Use the existing versioned dataset
contract/evaluator in [DATASET.md](DATASET.md), preserving historical provisional
labels and recording source/provenance, exact media hashes and complete coverage.

1. Obtain representative moving-camera recordings with independent complete
   attempt/outcome annotations, including negatives, occlusions, pans, zooms,
   scene cuts, replays and free throws. Reserve recordings by confirmed original
   game/session before tuning; neighboring filenames do not establish provenance.
   Class-labeled short clips alone cannot measure missed attempts and false
   alarms throughout continuous video.
2. Establish a measured baseline and error inventory before changing detectors
   or tracking defaults. Improve tiny-ball/hoop detection, preserve observed
   acquisition evidence, and model shot phases/outcomes through time. Validate
   field-goal/free-throw distinction before reporting FG%; handle replays before
   counting unique attempts. Camera compensation alone does not solve occlusion.
3. Freeze code, weights, settings, splits and matching rules before a new held-out
   evaluation. Initial engineering targets for review: at least 300 labeled
   attempts from six held-out recordings, attempt precision/recall at least 98%,
   correctly detected-and-classified over all attempts at least 95%, and unknown
   predictions at most 2%. These are proposed targets, **not measured results**
   or a guarantee about every uploaded video. Report per-recording count errors,
   field-goal percentage error, confidence intervals, errors by footage type and
   coverage of automatic refusal/abstention. Do not remove hard clips or unknowns
   from denominators to pass.
4. Independently review and rerun the frozen candidate. Only then implement an
   accuracy-qualified automatic-statistics path for the supported input scope.
   Insufficient footage should produce an explicit unavailable/partial result,
   never fabricated totals or a demand that uploaders repair the model's output.

Current work: [COU-8](http://127.0.0.1:3100/COU/issues/COU-8) tracking experiment,
[COU-9](http://127.0.0.1:3100/COU/issues/COU-9) independent data/accuracy review,
[COU-10](http://127.0.0.1:3100/COU/issues/COU-10) automatic report and integrity.
No production deployment, push or merge is implied by local checks or staging.
