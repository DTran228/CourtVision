# CourtVision progress

## C0 — audit and preserve

- Read the supplied guideline, chat AGENTS.md and current source before edits.
- Preserved the four pre-existing user changes and saved experiment artifacts.
- Existing CV tests: 58 passed (outside sandbox; sandbox temp permissions failed).
- Mobile baseline: `cd mobile; npm run typecheck` passed.
- Added current-state comparison and architecture decisions.
- Next: inventory real timestamps/hashes, then C1 evaluation before tuning.

Acceptance gates involving real labels, phone use, paid cloud or participants
remain open until explicitly verified. See later entries for exact commands.

## C1 — evaluation contract

- Added versioned JSONL validation, recording-session split isolation, fixed
  0.15-second matching tolerance, one-to-one matching, confusion, unknown rate,
  count error, timestamp error and reviewed-negative FP/min.
- `python -m tools.inventory`: recorded 4 local inputs, model/source hashes,
  package versions and real PTS. Original files were read only.
- `python -m unittest cv.tests.test_dataset -v`: **5 passed**.
- Human footage provenance and held-out labels are missing. No accuracy claim.
- Understand: splits must group original recordings; unknowns stay in denominators.
- Next: experimental association on saved detections, baseline stays default.

## C2 — experimental association; quality gate open

- Added bounded candidate tracks, one-to-one motion/size matching, conservative
  identity resets and observed/predicted separation. Kept baseline default.
- `python -m unittest cv.tests.test_candidate_tracker cv.tests.test_dataset -v`:
  **11 passed**.
- Initial ablation command used an inspection folder without summary.json and
  failed. Corrected input to `cv/output/m3-threepointshootout25/model-detections`.
- `python -m tools.ablate --detections cv/output/m3-threepointshootout25/model-detections --output docs/evidence/association-development.json`: passed.
  Baseline 1/2/5 vs candidate 2/1/15 possible make/miss/unknown. Not an accuracy
  gain; candidate remains experimental. See ASSOCIATION.md for limitations.
- PTS inventory found threemade/threemiss are VFR; 20secplay/shootout are CFR.
  Product rejects the VFR originals; historical CLI remains available.
- Next: complete local durable jobs, review and mobile integration.

## C3 — local product implementation

- Added bounded streamed uploads with full decode/PTS checks, durable SQLite job
  acceptance and atomic claims, explicit worker OS lock, attempt isolation,
  interrupted recovery, bounded transient retries and idempotency conflicts.
- Added immutable automatic results, review revision snapshots, manual add/edit/
  remove, completeness-aware summaries, history and HTTP range media seeking.
- Expo now uploads, polls with backoff, resumes recent jobs, plays/seeks candidates,
  edits/persists reviews and compares completed session percentages.
- Added PyAV 16.1.0 and SDK-compatible expo-video ~57.0.5. Install sandbox DNS
  failures were rerun with approval. No state-management/multipart/queue dependency.
- First `python -m unittest tests.test_product -v`: 8 pass, 1 failure, 1 error.
  Fixed Windows lock conflict handling and a test relying on sorted review order.
- Rerun: **10 passed** in 2.934 s, including real synthetic-video upload/decode,
  worker, range request, interrupted stream, restart/retry, revision conflicts,
  source tampering, and review add/delete/unknown counts. No real model in tests.
- `cd mobile; npm run typecheck`: initial SDK fullscreen prop mismatch fixed
  against installed types; rerun passed.
- Starlette warns that its httpx TestClient adapter is deprecated; it currently
  works. npm install reported dependency advisories; see final audit entry.
- Phone walk-through remains unverified; local real-model smoke is next.

## C4 — optional Modal adapter; live gate open

- Installed optional SDK 1.6.3 and inspected actual API signatures; checked official
  invocation/lifecycle/Volume docs. Added pinned image/deployment definition,
  scale-to-zero with one container, warm model reuse and unique attempt paths.
- Dispatch intent/call ID are durable. Known calls resume; ambiguous dispatch cannot
  auto-retry. Downloads are confined and verified against completion manifests.
- `python -m unittest tests.test_cloud -v`: **4 passed**, all with fake transport.
- `python -c "import cloud.modal_app"`: passed locally, no deployment invoked.
- User confirmed local/tooling first, without cloud inputs/budget or human labels.
  Live CPU/Modal parity, cost, container lifecycle and SDK network behavior remain
  unverified. No frame batching/half precision/skipping before parity.
- Understand: a saved call ID resumes work; a mock is not evidence of GPU speed.

## C5 — evidence tooling; controlled benchmark and study gates open

- Added frozen manifests, bounded explicit-paid benchmark CLI, raw append-only
  request/job/run/result JSON, failure retention, summary JSON/CSV, parity checker,
  sample-aware statistics and formative user-study protocol. No invented impact.
- `python -m benchmarks.manifest --videos cv/sample_videos/20secplay.mp4 cv/sample_videos/threepointshootout25.mkv --output data/benchmark-pilot.json`: passed (2 eligible inputs; fewer than 5).
- `python -m benchmarks.run --manifest data/benchmark-pilot.json --runner local --pilot --dry-run --output benchmarks/runs/pilot`: passed, 2 planned runs, no upload.
- Repeated saved-detection ablation separating association-only/time-aware settings
  gave the same candidate counts (2/1/15); baseline remains 1/2/5 and the default.
- Full benchmark needs >=5 varied clips and repeated cold/warm runs. No held-out
  human labels, GPU measurements, billing export or participants are available.

## Integration verification (2026-10-31)

- `python -m tools.demo --synthetic --output data/demo-synthetic`: plumbing passed;
  first evaluator invocation rejected the hardcoded floating-point interval end.
  Fixed fixture to use the measured duration and reran into demo-synthetic-v2.
- Evaluator CLI on demo-synthetic-v2: passed, 1 scripted attempt matched. This is
  synthetic behavior verification, **not basketball accuracy**.
- Initial real-demo attempt in sandbox stalled before database initialization and
  was stopped. Rerun outside sandbox succeeded; no result was claimed from the stall.
- Real pinned E-BARD CPU smoke through upload/job/worker/review:
  - 20secplay: 1,408 frames, 0 candidates; pipeline 99.083 s, local in-process
    upload-to-review-ready 107.216 s; review revision 1 saved, incomplete.
  - shootout: 3,772 frames, 8 candidates (1/2/5 made/missed/unknown estimates);
    pipeline 217.534 s, local in-process upload-to-review-ready 234.829 s;
    review revision 1 saved, incomplete.
  These are single uncontrolled smoke runs, not comparable GPU benchmarks or phone
  latency. See docs/evidence for copied summaries and local data directories for
  full logs/results. Historical experiments were not overwritten.
- `python -m tools.checks`: **87 passed** in 6.639 s before the final benchmark
  failure-denominator regression was added; final rerun recorded below.
- `python -m pip check`: passed. Python compileall and git diff --check passed.
- iOS export first failed writing Hermes bytecode to sandbox Temp (permission
  denied); rerun outside sandbox is recorded below. Typecheck passed.
- npm audit initially reported 18 advisories including one critical. Updated only
  shell-quote, node-forge and source-map-js within allowed ranges; now 15 remain
  (2 low, 11 moderate, 2 high), no critical. Remaining Expo-chain remediation
  proposes a major SDK upgrade, deferred to a separate compatibility change.

## Final verification and handoff

- `python -m tools.checks --report docs/evidence/final-checks.json`: **89 passed**,
  0 failures/errors/skips, unittest elapsed 8.726 s. Includes the original 58 tests,
  dataset matching/split guards, candidate association/time-aware 30/60 FPS,
  product persistence/failures and offline Modal/benchmark checks.
- Final `cd mobile; npm run typecheck`: passed.
- `npx expo export --platform ios --output-dir ../data/mobile-ios-export-final`:
  passed, 608 modules, Hermes bundle index-e6db650237b7d69f1541cb1b18af5fca.hbc.
  This is a JS/Hermes export, not a native iPhone installation/device test.
- `python -m tools.http_smoke --output data/http-smoke`: passed. Separate loopback
  API/worker processes, real model on tiny synthetic video, saved revision 1 and
  verified the review survived a real API restart. Child processes were stopped.
- `python -m benchmarks.summarize data/http-smoke/runs --output data/http-smoke-summary`:
  passed, 1 raw run/1 group, p95 suppressed. This is plumbing evidence, not a
  controlled basketball performance experiment.
- `python -m tools.collect_evidence`: copied real smoke summaries/results/manifests,
  loopback JSON/CSV and machine/package metadata without copying private videos.
- Hash comparison against C0 inventory: cv/M3.md and all 10 original experiment
  files unchanged, including both user-provided untracked experiment files.
- `npm audit --json` raw report saved to docs/evidence/npm-audit.json; expected
  exit 1 because 15 advisories remain. It is not counted as a passing security scan.

| Milestone | Delivered | Acceptance still requiring external evidence |
| --- | --- | --- |
| C0 | Repository comparison, source/input/dependency inventory, existing regressions preserved | None for local audit |
| C1 | Dataset contract/evaluator, synthetic regression reproduction | Human labels, provenance-confirmed session-held-out dataset |
| C2 | Experimental candidate association, saved-input ablations, regression checks | Measured accuracy/coverage improvement; baseline remains shipped default |
| C3 | Local upload/job/worker/results/review/history, real-model and process smoke | Two-clip phone walk-through and native playback/upload validation |
| C4 | Optional adapter/deployment definition, offline integration checks and runbook | Approved footage/budget/credentials, deployed GPU parity/lifecycle/cost |
| C5 | Frozen-manifest runner, raw evidence, summary/parity tooling, study/claim docs | Five varied eligible clips, repeated cold/warm CPU/GPU runs, actual participants |

Start with RUNBOOK.md for commands and the review workflow. DATASET.md,
ASSOCIATION.md, MODAL.md, BENCHMARKS.md and RESUME_CLAIMS.md explain the open gates.
Do not describe these external gates as passed or turn old targets into results.

## README and cover refresh (2026-11-01)

- Rewrote the root README around "Your basketball practice review app." with
  product features, setup, API/worker/Expo startup, phone connection, video
  requirements, synthetic/real-model demos, checks and troubleshooting.
- Preserved the previous README in docs/history/README-learning.md. Its text and
  commands are unchanged; relative links were adjusted for the archive location.
- Created docs/assets/courtvision-cover.png with the built-in image_gen tool,
  verified the CourtVision wordmark visually, and linked the image from README.
  The 2172 x 724 PNG is conceptual cover artwork, not a product screenshot.
  The exact generation prompt is saved beside the asset.
- Documentation checks: 22 README links and 9 archive links checked; local paths
  and navigation anchors passed. Archive preservation comparison passed. PNG
  dimensions/format/integrity passed; git diff --check passed.
- Application code and dependencies were unchanged. Existing test evidence remains
  the recorded 89-test run; no new application test run was needed for this edit.

## Product-focused README refinement (2026-11-01)

- Reworked the README using the user's reference screenshots for structure:
  centered product introduction, "Why CourtVision?", benefit-led feature bullets,
  a concrete workflow, complete Quick Start, footage guidance and a plain-language FAQ.
- Moved stack, checks, configuration and engineering documents into an expandable
  developer section. Kept current local-from-source installation explicit and
  preserved the actual device/quality/cloud validation status near the end.
- Reused the existing cover and learning archive; application code was unchanged.
- Documentation checks passed: 20 file/image/navigation references, all setup/demo/
  check command targets, balanced code fences and 3 expandable sections, plus
  git diff --check. No application tests were rerun for this documentation edit.

## README visual guides (2026-11-01)

- Replaced the three illustrative README tables (workflow, setup requirements,
  video requirements) with AI-generated infographics using the built-in image_gen
  tool, matching the existing CourtVision cover. The cover itself was unchanged.
- Saved the workflow, setup and footage-guide PNGs in docs/assets and the exact
  generation prompt set in courtvision-infographics.prompts.md. Reviewed visible
  spelling, workflow order and input-limit units against the app/source contract.
- Preserved the complete instructions as expandable text equivalents and added
  descriptive alt text. The developer documentation links remain clickable text.
- Checks passed: 23 README links/image/navigation targets, 6 balanced expandable
  sections, code fences, text equivalents, and PNG format/integrity/dimensions.
  Copies match the generated originals by SHA-256. git diff --check passed.
- Application code, dependencies and measured test/benchmark evidence were unchanged.

## Selective game analysis resumed (2026-11-28)

- Adopted the narrower next milestone: offline analysis of wide sideline footage
  with moderate pan/zoom, reliable resolved decisions, explicit unknown outcomes
  and unavailable segments, with no required uploader corrections. This is a
  target, not current qualified behavior.
- Extended the existing dataset scorer, keeping its frozen matching rule. Added
  verified precision over all resolved predictions (including confident false
  alarms/duplicates), resolved-attempt coverage and annotation-time coverage.
  Sixteen targeted dataset/baseline tests passed; synthetic tests do not measure
  basketball accuracy. Independent Paperclip QA: COU-15.
- Rehashed the 12 reused Basketball-51 development clips and recorded the existing
  data gap in `evidence/selective-analysis-2026-11-28.json`. Their filename groups
  remain unconfirmed and clip classes are not exhaustive timestamped annotations.
  No fresh held-out moving-game benchmark is claimed.
- Paperclip project/workspace points to C:/dev/CourtVision and agents were assigned
  bounded work against HEAD fd61bf57626e67e6cac0daa9e8a96b577d150910 plus dirty-file
  hashes. COU-14 owns a local two-class detector experiment; it must not change
  deployed weights or use reserved-test images. See its dated evidence report for
  measured results. Existing user changes are preserved; no new dependencies,
  services, paid jobs, push or deployment are part of this increment.
- COU-14 completed its single three-epoch CPU training run (176.94 s, 96 optimizer
  updates). The candidate did not improve overall ball/hoop localization on the
  fixed 32-image development comparison, so shipped weights remain unchanged.
  Details and limits: `evidence/local-detector-2026-11-28/report.md`.
- Fixed the QA-reported non-boolean `fully_reviewed` input defect. The final clean
  CPU offline suite passed 141 tests, zero failures/errors/skips. The initial
  restricted run stalled on an in-process API test; it was stopped and rerun
  outside that restriction. See `evidence/selective-analysis-checks-final-2026-11-28.json`.
- Original-resolution follow-up: preserved the existing fused four-class model
  and completed 96 updates in 86.12 s (subprocess 94.38 s). Initial guard and
  monitoring failures are preserved separately. Final object metrics were mixed;
  independent COU-17 QA reproduced every per-class value to nine decimal places.
  No detector promotion. See `evidence/local-finetune-2026-11-28/v3/report.md`.
- Paired inference on the existing 23.47-second game file produced zero shot
  candidates with both checkpoints. More predicted ball boxes are not better
  ball accuracy. Complete outputs verify; the first partial timed-out candidate
  is excluded. See `evidence/native-game-2026-11-28-report.md`. Product runtime
  source still matches the 141-test check; remaining milestones are unqualified.
