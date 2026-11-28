# COU-11 independent QA

Decision: approve the bounded development baseline. No acceptance-blocking implementation findings. This approves the evidence utility and baseline report, not reliable game statistics or production release.

## Executed checks

- `.venv/Scripts/python.exe -m unittest tests.test_game_baseline -v`: all six tests passed.
- Verified all 118 files in the submitted artifact index; all 12 input hashes; publisher metadata and page hashes; model, config, utility and current pipeline source hashes; each completion manifest and its artifact hashes. No mismatches.
- Reconstructed selection from 7,400 cached metadata rows: the same 12 files, two per each of six source classes, provisional hints v108/v111. File sizes match publisher metadata; 7,410,617 raw bytes. No new downloads.
- Fresh real CPU inference: `.venv/Scripts/python.exe tools/game_baseline.py run data/game-baseline-v2/manifest-inspected.json data/game-baseline-qa-20261127-review`. Restored process-local SystemRoot/WINDIR and USERPROFILE in this stripped shell and reused the existing ignored YOLO_CONFIG_DIR. Exit 0, attempted 12, complete 12, excluded 0, failed 0. No paid/cloud execution.
- The new run has identical per-clip errors, availability and summaries. All 60 detection/track/state/scene/media files match the original byte-for-byte. Same manifest/model/config/code hashes. Results: 1,956 frames, ball availability 413, hoop 1,341, both 344, observed track 404; 11 no-candidate clips, one unknown candidate, zero resolved outcomes.
- Separate temporary utility probe: a placeholder exclusion, changed input hash, and mocked pipeline runtime failure produce attempted 3 / excluded 1 / failed 2 with explicit reasons. This checks reporting only; its synthetic failure is not model inference evidence. The initial probe encountered the shell's missing SystemRoot and passed after restoring process-local Windows environment values.
- Visually inspected diagnostic sheets for clips 00, 03 and 08. Clip 00 frames 50–80 and clip 08 sampled frames contain hoop boxes over spectators rather than the visible rim. Clip 03 frame 35 has a ball detection while selected-track status is missing, followed by observed status at frame 37. This supports distinguishing detector localization from selection gaps. Visual review was sampled, not exhaustive annotation.

## Findings and limits

**High product limitation, already disclosed:** the current default resolves no outcomes on these 12 development clips. Reproduce with the command above, then inspect report.json and each result.json. This is an observed accuracy blocker for the larger upload-only target, not a defect in the baseline deliverable. The evidence does not establish performance on higher-resolution owner footage.

**Source inference:** the utility uses the normal pinned model pipeline, defaults to CPU, refuses existing output directories, checks input/model hashes, and records per-clip exclusions and failures. No framework or dependency was added by this scoped utility. The report correctly treats source classes as clip labels, filename groups as provisional, and the cohort as development evidence. The initial 12 runtime failures are retained separately rather than counted as 12 additional independent clips.

No acquisition/network retry was performed during QA. Dataset license/version and alternative-weight inventory were checked against the saved provenance, not independently refreshed online. No full-video recall, precision or outcome-accuracy estimate follows from these source labels. Zero wrong resolved outcomes carries no accuracy evidence when zero outcomes are resolved.

QA wrote only this report, its companion JSON and new ignored QA outputs. Product source and owner changes were not edited, staged or committed. Current pipeline hash remains `1b851ba92c3a823afcdb7e97148e4cb6c45fef24de7b605b4e2bddcc0e311a4e`. No root Ultralytics directory was present; existing settings remain under ignored data/game-baseline-runtime/Ultralytics.

Machine-readable checks and rerun hashes: [game-baseline-qa-2026-11-27.json](game-baseline-qa-2026-11-27.json). Local complete rerun: data/game-baseline-qa-20261127-review/report.json.
