# Moving-game development baseline — COU-11

12/12 real public clips completed pinned E-BARD CPU inference. **11 clips have no candidate; one ft0 clip has one unknown. No resolved makes or misses.** This is a reproducible failure baseline, not reliable final statistics or whole-video recall. No product defaults changed, no training, no injected detectors, no uploader correction dependency, no cloud/paid calls, and no private footage upload.

## Data and denominator

Public [Basketball-51 publisher](https://www.kaggle.com/datasets/sarbagyashakya/basketball-51-dataset), version 1, publisher license Apache 2.0. Full publisher wording, punctuation and codes are in ignored data/game-baseline-v2/publisher-definitions.json. Classes: Two point miss (2p0), Two point make (2p1), Three point miss (3p0), Three point make (3p1), Free throw miss (ft0), Free throw make (ft1). These are **source clip classes**, not contact-window annotations, human-confirmed labels or exhaustive event counts.

Lexical first file <=5MiB per distinct filename hint, two hints per class, from 37 modest metadata pages (7,400 file rows, not the complete archive). Hints v108/v111 are provisional filename strings; no confirmed game/session IDs and no held-out split. First 2p0/v108 clip was previously explored by root; all samples are development evidence. Each clip decoded completely; 12 evenly spaced frames per clip inspected by engineer agent for basketball/placeholder eligibility. No Basketball-51 placeholders found. The prior NSVA HTTP200 VIDEO NOT AVAILABLE event is an excluded source-access example outside this 12-clip cohort.

Raw media downloaded: **7,410,617 bytes (7.07 MiB)**, 12 files, no archives/credentials. Saved metadata response files occupy 3,050,895 bytes (includes duplicate first-page probes); no alternative weights downloaded. Task research transfers remain under 150MiB and media under 100MiB. Earlier research downloads were reused, not repeated apart from the selected development sample. Videos, contact sheets and raw source metadata remain in ignored data/; this report/artifact contains no footage.

Final inference denominator: attempted 12, complete 12, excluded 0, failed 0. Initial runtime attempt remains in ../game-baseline-2026-11-27/report.json: attempted 12, complete 0, failed 12 due to missing home-directory environment, before model inference. These are two attempts over the same 12 inputs, never 24 independent samples. Empty data/game-baseline-v1 was an acquisition preflight failure from Windows default text encoding, before downloads; utility now reads source metadata as UTF-8.

## Exact configuration and evidence

- Default settings: {"confidence": 0.25, "image_size": 704, "tracker": "baseline", "recovery": false}; device cpu.
- Model SHA256: `dfe3534d51bb21024d1a400c37f0c1fbf0c8b96ea9a56a5f3cb5454813bfd641`.
- Pipeline source SHA256: `1b851ba92c3a823afcdb7e97148e4cb6c45fef24de7b605b4e2bddcc0e311a4e` (actual current owner workspace source, held constant during every run).
- Config SHA256: `7d722584999fecaf3f81d8bd159a90321b6067e1bd1790a8870c46b14b6b43ed`.
- Utility SHA256: `8cdbf3c8512833741f27997cd09c24a13faf48308a63f3617df11b1fe998fbfe`.
- Per-clip raw input hashes, versioned download URLs, sizes, decode counts, inspection hashes, metadata page hashes: report.json -> source_manifest.
- Each sample directory has result.json, media.json, detections/tracks/states/scenes.jsonl and completion manifest with artifact hashes. Console logs retained. No favorable-candidate selection.
- Runtime versions, loaded model classes (basketball/hoop/player/referee), official HF metadata inventory and license are in provenance.json. Wrapper filters basketball/hoop.

## Inventory

Ball/hoop columns count frames with **any raw class detection**, not correctly located ground-truth objects. Both means both raw classes in the same frame. Track means observed selected ball. C/U means candidates/unknowns. Every make/miss output count is zero; every duplicate/multiple-output flag is false in this run, with explicit accounting retained in report.json.

| Index | Clip | Source class | Frames | Ball | Hoop | Both | Track | C/U |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 00 | 2p0_v108_000437_x264 | 2p0 | 146 | 14 | 48 | 8 | 14 | 0 / 0 |
| 01 | 2p0_v111_000349_x264 | 2p0 | 180 | 25 | 169 | 25 | 25 | 0 / 0 |
| 02 | 2p1_v108_000340_x264 | 2p1 | 146 | 23 | 46 | 1 | 23 | 0 / 0 |
| 03 | 2p1_v111_000459_x264 | 2p1 | 180 | 61 | 168 | 61 | 60 | 0 / 0 |
| 04 | 3p0_v108_000322_x264 | 3p0 | 146 | 3 | 58 | 2 | 3 | 0 / 0 |
| 05 | 3p0_v111_000251_x264 | 3p0 | 180 | 41 | 171 | 37 | 41 | 0 / 0 |
| 06 | 3p1_v108_001141_x264 | 3p1 | 146 | 11 | 77 | 9 | 11 | 0 / 0 |
| 07 | 3p1_v111_000323_x264 | 3p1 | 180 | 40 | 176 | 40 | 33 | 0 / 0 |
| 08 | ft0_v108_002649_x264 | ft0 | 146 | 78 | 133 | 77 | 78 | 1 / 1 |
| 09 | ft0_v111_001758_x264 | ft0 | 180 | 34 | 1 | 1 | 34 | 0 / 0 |
| 10 | ft1_v108_000302_x264 | ft1 | 146 | 24 | 141 | 24 | 24 | 0 / 0 |
| 11 | ft1_v111_000411_x264 | ft1 | 180 | 59 | 153 | 59 | 58 | 0 / 0 |

Across 1,956 frames: ball raw availability 413, hoop 1341, both 344; 9 raw-ball frames have no observed selected track. Total measured pipeline time 198.4s. Counts do not establish detector precision, shot recall, duplicate rate or outcome accuracy. There are no temporally matched predictions to score against source labels. Zero wrong resolved outcomes is vacuous because zero outcomes were resolved.

## Inspected error evidence

Diagnostic sheets remain local in data/game-baseline-v2, indexed/hashed in frame-inspection.json; frame IDs point to the published JSONL logs. Inspection is sampled and agent-reviewed, not a new human ground-truth dataset.

- 00/01: sampled hoop boxes sit in crowd beside the actual rim. Several sampled shot frames have no ball box. Hoop frame totals therefore overstate useful rim evidence.
- 02: observed ball tracks during the advance; raw ball/hoop disappear on inspected layup/rim frames 70–100. This is detector absence before tracking, not a tracker selection explanation.
- 03 frame35: a ballhandler ball detection is present but tracker is missing; reacquired at37. A real selection gap also exists.
- 07 frames29–31: unselected ball boxes near receiving player; frames130–132 include suspect green boxes over basket/crowd. The inventory deliberately distinguishes a selection gap from a proven true-ball tracking failure.
- 08 (ft0): one unknown, evidence frames74/75, start3.0864s/end3.7955s, reason “Ball or hoop observation missing beyond gap allowance.” Inspected surrounding frames show incorrectly located hoop boxes and ball gaps. This cannot be upgraded to source-label missed, nor counted as a correctly matched shot.
- Remaining clips: raw availability and every unselected frame are enumerated in report.json. Not every detection is visually adjudicated.

The immediate blocker is useful small-ball/rim localization in 320x240 compressed broadcast clips with pans/cuts; track association gaps are an additional issue. This does not prove how the same system performs on higher-resolution owner footage. Existing root 1280 experiment is not promoted: it lost all hoop detections on the explored sample. No model/default changes are proposed by this task.

## Alternative source check

[Official E-BARD repository](https://huggingface.co/GabrieleGiudici/E-BARD-detection-models) API revision aae99b56aadd2f1c40f1a402fd465dd666fbc8da lists only BODD_yolov8n_0001.pt (6,151,282 bytes), hash equal to current pinned weights; ONNX is the same named model in another serialization. RF-DETR checkpoints use another family and are 120,811,190–483,314,682 bytes, exceeding 50MiB. No qualifying better compatible pretrained variant was exposed; no alternative experiment or download. Official model card declares CC-BY-4.0; this is separate from the dataset's Apache 2.0 publisher metadata.

## Reproduce and verify

Use the existing local .venv and cached ignored data; no installations required. In the stripped command runtime, set SystemRoot/WINDIR to C:/Windows and USERPROFILE to the actual Windows user directory. Precreate data/game-baseline-runtime/Ultralytics and set YOLO_CONFIG_DIR to its parent so Ultralytics writes only ignored workspace data. Ordinary developer shells already supply Windows environment values.

```powershell
.venv/Scripts/python.exe -m unittest tests.test_game_baseline -v
.venv/Scripts/python.exe tools/game_baseline.py run data/game-baseline-v2/manifest-inspected.json data/game-baseline-repeat-NEW
```

For reacquisition, the utility consumes saved basketball51-page200.json and basketball51-page-2.json through -37.json plus basketball51-metadata.json under data/auto-analysis-research. Pages were read from the public `/api/v1/datasets/list/sarbagyashakya/basketball-51-dataset?pageSize=200` endpoint, following nextPageTokenNullable as pageToken (not guessing file URLs or downloading archives). Their hashes are recorded. Run `tools/game_baseline.py acquire data/game-baseline-acquisition-NEW`; inspect the resulting sheets and save a **new** manifest with per-clip inspection decision basketball_footage or an explicit exclusion, preserving original. Original manifest-inspected.json contains the exact decisions used here. This research inspection is performed by the engineer, not requested from the uploader.

Output destinations refuse overwrite. Inputs are checked against recorded hashes, model against pinned hash, settings/code pinned per attempt. Exclusions/failures remain records in the attempted denominator. Tests cover malformed/mismatched publisher labels, pending/placeholder/invalid/failed eligibility, duplicates, multiple/opposite/unknown outputs, detection-vs-selection inventory, and overwrite refusal. Six tests passed; all 12 result/completion/input hashes and current source/config/model consistency verified (checks.json).

Only tools/game_baseline.py, tests/test_game_baseline.py, docs/evidence/game-baseline-* and ignored task data were authored. Owner pipeline/API/mobile/scenes/worker changes remain untouched and unstaged. Independent QA is requested through COU-11's configured review policy; this report is not QA approval or release approval.
