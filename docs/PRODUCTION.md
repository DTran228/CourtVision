# CourtVision private-release qualification

> **Owner scope update:** the target is now upload-only reliable statistics for
> **moving-camera game footage**, without required end-user review. This target
> is **not release-ready**. See [current automatic analysis work](AUTOMATIC_ANALYSIS.md)
> and Paperclip COU-8/9/10. The 70-file manifest and qualification below describe
> the preceding SDK58 practice-review candidate; they do not certify the new
> pipeline, report screen or broader accuracy scope. Historical checks are not
> current-source approval. No automatic-statistics production release occurred.

**Current disposition: not release-ready.** The SDK 58 upgrade and scoped code
fixes have passed independent Paperclip QA. Physical iPhone acceptance and CI
on a committed release candidate remain open. Nothing has been deployed to
production or pushed to GitHub.

## Scope and candidate

The owner selected one user on a personal computer and trusted private network.
Keep FastAPI, SQLite/local files, one CPU worker, and the existing review flow.
Modal stays disabled. Supported analysis input remains one visible hoop, mostly
stationary camera, one active shot at a time, CFR/zero timeline, at most 120
seconds / 250 MiB / 1080p. These limits are source contracts, not measured load
or accuracy guarantees. Automatic shot outcomes remain estimates to review.

Base revision: `ea82dbff80c3948ffcd0c0f46b615ad55c81b008`, branch `main`, plus
the uncommitted changes in this checkout. Remote main matched that base at
inspection. No product commit, branch push, PR, merge or production action was
performed. Exact changed-file hashes accompany the qualification evidence.
See the [70-file candidate manifest](evidence/candidate-source-2026-11-27.json).
No schema migration was introduced. The default data/courtvision.sqlite3 was
absent at inspection; a differently configured production data directory has
not been qualified by the disposable staging evidence.

At entry, README.md and docs/PROGRESS.md were modified and four illustration
assets were untracked. Owner work was preserved. The current README adds only
four setup hunks on top of a saved owner snapshot: SDK58/Node24.15, the qualified
CPU install, current setup links and matching Expo login guidance. PROGRESS and
artwork were not edited. No on-disk AGENTS.md was found in the product/ancestors;
the owner's supplied instructions apply.

## Completed changes

- `tools/preflight.py` checks the pinned model SHA256, a temporary data-directory
  write probe, and read-only SQLite integrity/foreign keys. Missing/corrupt
  inputs produce redacted diagnostics and nonzero exits. Existing DB/WAL data
  is preserved; no DB initialization, repair or migration is performed.
- Review correction controls are disabled during pending save/reload. Failed
  requests retain unsaved edits and invalid timestamp drafts for correction.
- Non-ASCII bearer input returns 401; extreme timestamps return 422 without
  changing reviews; absent original media returns an actionable 404. Normal
  authenticated byte ranges remain 206. No broad exception handler was added.
- Mobile upgraded through the official `expo-upgrade` skill to stable SDK58:
  React 19.3.0, React Native 0.88.1 and the SDK-matched native modules. Existing
  navigation and review behavior were retained. No native ios/android folders
  were generated; this project uses Continuous Native Generation.
- `constraints-local.txt` records 52 existing dependency versions qualified in a
  fresh Windows/Python3.12 CPU environment. CI is prepared for that environment
  and Node24.15.0, including the mobile request-race regressions.
- [OPERATIONS.md](OPERATIONS.md), [RUNBOOK.md](RUNBOOK.md) and the
  [iPhone walkthrough](PHONE_ACCEPTANCE.md) cover startup, tokens, recovery and
  the remaining device checks. The pre-upgrade source/lock snapshot is retained
  under ignored data/sdk58-baseline-2026-11-27/.

## Executed checks and their limits

| Check | Result and evidence | What it establishes |
| --- | --- | --- |
| Final backend in a fresh CPU venv | 99 passed, 0 failures/errors/skips; [report](evidence/production-final-backend-checks-2026-11-27.json) | CV/product/cloud-adapter/benchmark regressions on the changed backend |
| Separate API/worker, actual pinned model, API restart | Passed in the fresh CPU venv; [report](evidence/production-clean-http-2026-11-27.json) | Authenticated upload, processing, saved review and persistence across a real process restart, using synthetic footage |
| Model and package consistency | Pinned model hash matches; pip check clean; [inventory](evidence/production-clean-python-packages-2026-11-27.json) | Selected model provenance and installed Python version set |
| Recovery | Fresh full-directory copy/restore preserved media hash and review revision; QA independently saved/reopened a restored review | Quiescent disposable local recovery, not a live or off-device backup |
| SDK58 clean npm ci | Passed; [upgrade evidence](evidence/sdk58-upgrade-2026-11-27.json) | Final npm lockfile installs in a clean dependency tree |
| SDK58 Doctor and version alignment | Doctor 20/20; install --check passed, independently repeated by QA | SDK/native-package compatibility checks |
| Mobile regression and TypeScript | 5/5 component tests and typechecks passed independently | Actual component source with simulated hooks/native props/API; native input timing remains a phone check |
| SDK58 clear-cache exports | iOS and Android Hermes exports passed; QA inspected receipts and binaries | Bundle generation, not a signed native build or physical playback/upload |
| SDK58 staging host | API health, token 401/200, Metro running and iOS SDK58 manifest passed; [report](evidence/sdk58-staging-host-2026-11-27.json) | Host-side service checks; physical iPhone results are still pending |
| Current dependency audit | 3 moderate, no high/critical entries; [report](evidence/sdk58-audit-2026-11-27.json) | QA traced current fingerprint/minimatch options to optimization level 1, outside the reported trigger; this is source inference, not exploit execution |
| GitHub state | [Read-only inspection](evidence/github-gates-2026-11-27.json): no remote workflows, main unprotected | Remote CI/review enforcement has not been configured or demonstrated |

The earlier 89/96-test reports, SDK57 exports and initial audit are retained as
baseline evidence. The original restricted-sandbox baseline hung in TestClient
and was interrupted; it is not a pass. Successful later checks used explicitly
qualified execution environments. After any relevant source/dependency change,
rerun affected checks and invalidate older evidence for those inputs.

## Actual Paperclip coordination

Runtime `paperclipai@2026.1117.0` is local at http://127.0.0.1:3100 with state in
C:/dev/paperclip-runtime. It runs as a hidden local process with logs, not a
Windows service. Restart when needed from the product directory:

```powershell
npx --yes paperclipai@2026.1117.0 run --data-dir C:/dev/paperclip-runtime
```

Company CourtVision: `cbc7c13b-9a9d-4047-8fc8-12654e55e2ec`.
Project: `a9b58a6c-262d-4304-8f60-da50a66e1991`; primary workspace
`75b64700-381f-4f10-82cf-a89fe91c5f98` points to C:/dev/CourtVision, main.
Stored shared-workspace concurrency is serialized. Agent runs verified the
actual path, base revision and inspected hashes before editing. Command-scoped
Git trust handled the known Windows ownership difference without global changes.

The two real Paperclip agents are Engineer/Lead
`3f1d1294-8aee-4bc3-9a82-cb56c71904be` and independent QA
`2bf80a99-32c9-44ba-817d-e334ed45d0c1`. No chat subagents were substituted.
There were no existing agents to reuse; company hiring approval was off. Timer
heartbeats are off; recorded company/agent cost caps are $5/$2.50 monthly.
Codex uses the existing ChatGPT login; no paid Modal or EAS run was requested.

| Task | Actual result |
| --- | --- |
| [COU-1](http://127.0.0.1:3100/COU/issues/COU-1) | Preflight/operations implemented and independently approved |
| [COU-2](http://127.0.0.1:3100/COU/issues/COU-2) | Independent release review completed with adverse findings and reproductions |
| [COU-4](http://127.0.0.1:3100/COU/issues/COU-4) | Lost-review-edit fix approved; failing-before/passing-after regressions recorded |
| [COU-5](http://127.0.0.1:3100/COU/issues/COU-5) | Controlled backend errors approved; three failing-before/passing-after cases recorded |
| [COU-6](http://127.0.0.1:3100/COU/issues/COU-6) | SDK57-only patch task cancelled as superseded by owner SDK58 request |
| [COU-7](http://127.0.0.1:3100/COU/issues/COU-7) | Official-skill SDK58 upgrade and supporting files independently approved |
| [COU-3](http://127.0.0.1:3100/COU/issues/COU-3) | Release qualification remains open for device and exact-candidate CI evidence |

Sixteen official Expo Framework skills were installed from expo/skills revision
335359577cbb61cf4097c14ac88ee2609726c85f; [installation receipt](evidence/expo-skills-installation-2026-11-27.json).
The applied overview/upgrade skill hashes are recorded there and in the agent's
SDK58 evidence. No source changes to Paperclip were needed. Its source bootstrap
was blocked by CRLF migration hashes; the isolated published runtime avoided
that source defect. The initial agent symlink failure was resolved after the
owner enabled Windows Developer Mode. These setup failures were not reported
as successful delegated work.

## Enforced gates and remaining release blockers

Paperclip's typed QA stages actually routed and recorded independent approval
for COU-1/4/5/7. Automated regressions reject the reproduced failures. Preflight
is an executable diagnostic; API/worker do not automatically run it. Check its
exit code before startup. `/health` proves API liveness only, not worker/model,
free disk, database readiness or native playback.

The GitHub workflow is prepared locally and uncommitted. It has not run remotely
and main has no required-check protection at the observed remote state. Markdown,
local test success and Paperclip approval do not enforce GitHub merge policy.

| Remaining blocker | Impact | Acceptance evidence still needed |
| --- | --- | --- |
| Physical iPhone on final SDK58 | Native upload, video headers/seek, permissions and disabled controls can behave differently from simulations | Complete PHONE_ACCEPTANCE.md on the fresh candidate, including saved edits/reopen and error/retry states |
| Committed candidate and CI | Current work is a dirty checkout; remote enforcement/run results are absent | Preserve owner edits, prepare the reviewed candidate, obtain exact-revision CI results and verify any required-review/check policy |
| Final staging/recovery handoff | A healthy API alone does not prove the full installed setup is usable | Host checks plus device walkthrough on isolated data; retain matching code/model/dependencies and a full quiescent backup/rollback path |

The current client path uses Expo Go and Metro. A separately installed/signed
iPhone app and its distribution have not been prepared or claimed. If that is
the intended production artifact, native build/distribution qualification is
additional work. No production or destructive-data action is authorized here.

Soon after release: retention/free-disk diagnostics, simpler worker diagnostics,
compatible dependency maintenance and broader footage evaluation. Keep the first
release bounded; accuracy, GPU speedup and review-time gains are unproven.

Before moving on, understand: Expo Go's native SDK must match the project; a JS
export is not a phone test; the backend token controls this single user's data;
a complete backup includes SQLite WAL state and original videos; predictions
remain estimates until reviewed. Current release disposition remains **not
release-ready** until the outstanding acceptance evidence is supplied.
