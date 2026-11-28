# Paired development-video diagnostic

Result: neither the shipped detector nor the final fine-tuned candidate produced
a shot candidate in the existing 23.47-second, 1,408-frame game clip. This does
not establish that there were no real attempts. Keep the shipped model; there
is no reliable-game-statistics or improvement claim.

The file is 1920x1080, but sampled frames show playback controls and re-encoded
broadcast footage. Pixel dimensions do not establish original camera detail.
It was already used in earlier development and has no independently exhaustive
timestamped shot annotations. It is not a fresh held-out benchmark.

| Raw output | Shipped | Fine-tuned candidate |
|---|---:|---:|
| Frames processed | 1,408 | 1,408 |
| Frames containing any predicted ball | 889 | 1,026 |
| Frames containing any predicted hoop | 1,195 | 1,195 |
| Frames containing both | 755 | 877 |
| Frames with an observed selected track | 794 | 887 |
| Shot candidates / resolved outcomes | 0 / 0 | 0 / 0 |

These are availability counts, **not** correct detections, recall or accuracy.
The increased ball count does not establish better localization. Provisional
assistant inspection of frames 1330, 1360, 1370 and 1400 found intermittent
near-rim evidence and predicted ball boxes on/near people or background details.
At frame 1370 the selected point is far left of the basket; no useful continuous
near-rim ball path is demonstrated by these samples. This inspection does not
create human ground truth or a complete attempt inventory.

Both completed outputs use the unchanged pipeline, default settings, exact same
video hash and their recorded checkpoint hashes. Both completion manifests and
artifact hashes verify. There are no product sessions, database changes or model
promotion from this probe.

The first paired run hit its 240-second cap after completing the shipped side;
its partial candidate output is excluded. Its source requested four Torch threads,
but the installed prediction backend can reset this to eight. The completed
shipped result was retained by its verified manifest. A separately declared
candidate-only run pinned four Torch threads through the public prediction
callback and completed in 117.44 seconds under its 180-second cap. All 1,408
prediction callbacks observed four Torch threads. No inference process from the
timed-out pair remained when checked. These are not controlled timing comparisons.

Local ignored artifacts under `data/selective-analysis-2026-11-28/`:

- `native-paired/shipped/00/`: completed shipped result and raw logs.
- `native-paired-execution.json`: first timeout; partial candidate excluded.
- `native-candidate-final/`: completed candidate result and raw logs.
- `native-final-recipe.json`, `native-final-report.json`,
  `native-final-execution.json`: hashes, counts, limits and observed threads.
- `compare_videos.py`, `finish_native.py`: exact one-off research utilities.
- `native-shot-audit.jpg`: local-only annotated inspection sheet. No images or
  video are included in this tracked report.

Next useful step is a fixed localization audit around the actual rim phase:
separate true ball observations from background/people, then test a rim-centered
detector crop or temporal ball model against the same frames. Loosening shot
rules against unverified boxes would not establish reliable outcomes. Independent
complete video annotations remain necessary for the target recall/precision.
