# Cached CPU ball replacement experiment — COU-12

**Negative result: the cached YOLO11s sports-ball detector did not recover a usable shot path in these four moving-game clips.** All four genuine CPU runs completed; the replacement produced zero candidates. The unchanged E-BARD baseline had three no-candidate clips and one unknown. Removing that unknown does not establish a correctly recognized shot. No scalar accuracy, release qualification, or default promotion follows from this experiment.

## Fixed experiment and provenance

Predeclared indices **0, 3, 6, 8**, in that order, from the inspected COU-11 manifest: 2p0, 2p1, 3p1, ft0. All 618 frames were decoded unchanged from the same local public Basketball-51 files. There were four attempted, four complete, zero excluded and zero failed cases. The inference/diagnostic run took 125.891 seconds on this machine. No threshold sweep, install, weight/media download, cloud/GPU/paid execution or private-video upload occurred.

This is a different moving-game cohort from the negative fixed-camera YOLO11/crop probes described in `cv/M3.md` and `cv/experiments/m3-reviewed-attempts.md`. It does not overturn those results. YOLO11s is a generic COCO sports-ball detector, not a validated basketball outcome model. Publisher classes are clip-level labels; filename v108/v111 groups remain provisional. Every sample is development-only. Visual findings below are provisional assistant judgments, not human ground truth.

Both local weight hashes were verified **before either model was deserialized**, and reverified at completion:

- E-BARD: `dfe3534d51bb21024d1a400c37f0c1fbf0c8b96ea9a56a5f3cb5454813bfd641`.
- YOLO11s: `85a76fe86dd8afe384648546b56a7a78580c7cb7b404fc595f97969322d502d5`, 19,313,732 bytes; cached official Ultralytics v8.3.0 asset provenance is recorded in `cv/M3.md`.
- Executed utility: `tools/local_ball_ablation.py`, SHA-256 `7218715b8b400ff1629dbd37c0b4d316cf20a091b5c0fab2aec6ce84f26c37ea`.
- Frozen CV source: `1b851ba92c3a823afcdb7e97148e4cb6c45fef24de7b605b4e2bddcc0e311a4e`. This hash describes CV source only; it is **not** claimed to cover the two-model wrapper.

`predeclared-recipe.json` was saved before model load/inference. `report.json` binds both model hashes, the wrapper hash, all 69 frozen source hashes, installed Ultralytics Python source hashes (including preprocessing/prediction/box scaling), package versions, baseline report hash, input hashes, config hash, actual model names/class mappings and effective prediction arguments. Class IDs were read from each model's names: E-BARD basketball/hoop and YOLO11s sports ball (actual ID 32, never hard-coded).

One cached YOLO11s instance ran `predict` on each original BGR frame with CPU, image size 704, confidence .25, and only the derived sports-ball class. Installed Ultralytics letterboxing/scaling defaults are retained; no experimental crops, masks, sharpening or extra enlargement. Full floating-point raw sports-ball boxes are saved separately from the adapter's E-BARD-format rounded boxes. The adapter replaces **all** original ball boxes, retains **every** exact saved E-BARD hoop box in order, and performs no confidence pooling or rim selection. The E-BARD model was loaded to inspect names; its detections were reused from the verified baseline, not recomputed.

This standalone research replay calls the frozen tracker/ShotAnalyzer helpers, recomputes and verifies SceneDetector decisions, and uses the identical saved PTS. It never injects a detector into `analyze_video`, creates an API result, or writes a product session. Original saved completion manifests and all artifacts passed hash checks. Original replay tracks/states matched every saved row, and candidate frame bounds/outcomes/reasons matched the saved results. All four scene logs had no confirmed boundary, including the visible early free-throw cut: exact reproduction is not proof the cut heuristic detects every cut.

## Inventory and outcome accounting

Numbers count frames with any raw ball box / an observed selected track, not true balls. Hoop availability is identical between variants. C/U means candidate/unknown count. Both resolved make and miss counts are zero throughout. All multiple-candidate and opposite-to-source-label resolved-output flags are false; no-candidate remains explicit in `report.json`.

| Index / source class | Frames | Original ball / track | Replacement ball / track | Saved hoop frames | Original C/U | Replacement C/U |
|---|---:|---:|---:|---:|---:|---:|
| 0 / 2p0 | 146 | 14 / 14 | 1 / 1 | 48 | 0 / 0 | 0 / 0 |
| 3 / 2p1 | 180 | 61 / 60 | 12 / 12 | 168 | 0 / 0 | 0 / 0 |
| 6 / 3p1 | 146 | 11 / 11 | 5 / 5 | 77 | 0 / 0 | 0 / 0 |
| 8 / ft0 | 146 | 78 / 78 | 140 / 140 | 133 | 1 / 1 | 0 / 0 |

## Original-frame inspection

Initial inspection used the existing 12-frame overview sheets for **all four** inputs before inference. They show real attempts and very small ball images; saved COU-11 diagnosis already warns that several hoop boxes sit in the crowd. The experiment generated original / E-BARD / replacement panels for **every frame**, without selecting favorable detections. Yellow boxes are balls; green boxes are saved hoops. All visual files remain in ignored `data/local-ball-2026-11-27/<index>-<stem>/`.

- **0:** inspected frames 64–87 around the attempt. Both methods lack a useful aerial path. The replacement's sole box, frame **68**, `[79.35,170.26,85.00,176.64]`, appears on a player's foot, far from the airborne shot. Green hoop boxes in this sequence sit left of the visible rim, in the crowd. This is a negative ball-recovery finding plus retained wrong rim geometry.
- **3:** inspected frames **16–31, 64–71, 80–87, 96–103**. Original E-BARD boxes in the drive sequence (for example **64, 67, 69**) follow the ball near the ballhandler: useful positive baseline observations exist, though they do not form a resolved shot. Replacement boxes are confined to **6, 7, 17–20, 22, 24–28**, with sampled **17–28** boxes appearing on shoes rather than the dribbled ball. There are no replacement ball boxes at all in the later reviewed drive/rim windows. Retained green hoop boxes are displaced from the visible rim. No candidate in either replay.
- **6:** inspected **16–23, 40–47, 56–63, 72–79, 120–127**. Original ball detections **19–21** follow a visible pass above a player; the replacement misses that pass. Its boxes **16, 18, 22, 27** sit against the left image edge rather than the visible ball, and **124** appears on a running player's foot. Neither detector supplies a useful ball path through the reviewed shot sequence. The original positive detections cannot be converted into an outcome by the replacement.
- **8, the only changed decision:** inspected **56–63 and every frame 72–95** in the original/box sheets, plus full original frames **68,72,74,75,77,80,81,83,85,88,91,95** enlarged 2x for display only. Original E-BARD boxes **72–77,79–81** follow the small airborne ball; these are useful positive observations. Its unknown candidate used **74/75**, ended **91**, and reported missing ball/hoop observation beyond the allowance. The saved hoop proxy is beside the real rim, so the unknown cannot be upgraded to the publisher's miss class. The replacement follows the **ABC logo**, around center `[298.18,220.26]`, on every frame **6–145** (140 frames), while the airborne ball is elsewhere. It also sometimes boxes a floor marking near `[168,169]`. There is no replacement true-ball recovery demonstrated in this window. The lost unknown is caused by substituting unrelated detections, not correct miss recognition.

`verification.json` lists the logo frames and selected-track frames explicitly, plus hashes for the extra original-frame sheet. The positive findings here are limited to useful original E-BARD ball observations and exact reproducibility. No useful new near-rim true-ball recovery was demonstrated by YOLO11s; higher free-throw availability is a false-positive increase.

## Checks, artifacts and next local step

Three utility guard tests passed: derive class IDs/reject absent classes, retain every hoop while replacing balls without pooling, and reject frame/PTS drift, missing rows and ordering mismatch. The existing scene/tracker/shot test subset also passed **31 tests**. Post-run checks verified every saved raw artifact hash, all per-frame retained hoops, raw-to-adapter box counts, saved model/config provenance, wrapper hash, and all **69** frozen source files. No owner changes were staged or committed.

The next useful local step is a **bounded offline localization audit**, using these existing frames and weights: record provisional true-ball/rim locations on a small fixed window (start with free-throw 68–95 and drive 64–103), measure saved hoop displacement and false stationary/foot boxes, and identify contiguous observations actually usable by association. This can distinguish localization failure from tracker selection without paid execution or changing production. Any later runtime correction needs separate evidence; do not tune shot thresholds against the current incorrect rim proxy or call the logo's stable track successful. The present ablation stops after this one configuration.

Raw JSONL/media metadata and all-frame sheets stay under ignored `data/`. The no-footage QA archive contains this utility, reports/verification/recipe, original baseline numerical artifacts, and replacement raw boxes/tracks/states/scenes; it excludes all images, videos and weights. `bundle-index.json` records its hash and exact member hashes. Independent QA should inspect the original frames locally, verify the frozen files and weight hashes, reproduce the saved-log comparison, and assess the changed free-throw decision. The task is handed to the configured independent QA stage, with no end-user review requirement and no reliable-full-analysis release claim.

Fresh reproduction from the project root (both destinations must be new):

```powershell
# Restore these only if the agent shell omits Windows runtime variables.
$env:SystemRoot='C:\Windows'; $env:WINDIR='C:\Windows'
$env:USERPROFILE='C:\Users\Duc Tran'
.venv/Scripts/python.exe tools/local_ball_ablation.py check
.venv/Scripts/python.exe -c "from pathlib import Path; import tools.local_ball_ablation as a; a.RAW=Path('data/local-ball-qa-new').resolve(); a.DOC=Path('docs/evidence/local-ball-qa-new').resolve(); a.run()"
```

The shipped `run` command uses the dated paths and refuses to overwrite this executed evidence. Installed runtime versions are recorded in `report.json`; inference is not promised bit-identical across other package/hardware versions.
