# COU-15: selective-analysis evaluator QA — 2026-11-28

Verdict: the selective-metric arithmetic passes independent checks for valid contract inputs. One low-severity input-validation finding remains. This is engineering QA, with no production or basketball-accuracy qualification.

## Reproducible finding

**P3 / Low — non-boolean full-review flags are accepted, then crash the new summary.**
In `cv/src/dataset.py:40`, validation tests truthiness without enforcing the documented boolean type. `score_clip()` at lines 123–124 treats the string `"false"` as full review; `summarize()` at line 149 then raises `TypeError` while summing it. The validator gap exists at HEAD; consuming the flag in the new summary exposes the crash. This affects malformed annotation JSON, not the tested valid boolean contract. It does not bypass the full-interval requirement for partially reviewed time.

Executed reproduction, from repository root:

```powershell
@'
from cv.tests.test_dataset import label
from cv.src.dataset import validate_dataset, score_clip, summarize
a = dict(label(), fully_reviewed="false")
validate_dataset([a])  # unexpectedly accepted
r = score_clip(a, [{"id":"fp","contact_seconds":9,"outcome":"made"}])
print(r["false_positives_per_minute"])  # 6.0
summarize([r])  # TypeError: unsupported operand type(s) for +: 'int' and 'str'
'@ | .\.venv\Scripts\python.exe -B -
```

Coordinator recommendation: reject flags whose type is not `bool`, and add an invalid-flag regression. No fix was applied.

## Execution evidence

Environment: existing `C:/dev/CourtVision/.venv/Scripts/python.exe`, Python 3.12.14, installed torch 2.14.0 and numpy 2.5.3. No installs, training, paid execution, deployment, commits, or product edits. Set process-local `SystemRoot=C:\Windows` and `WINDIR=C:\Windows` for the broader checks: the stripped shell initially failed importing `unittest.mock` with WinError 10106; the corrected rerun passed.

- `.\.venv\Scripts\python.exe -B -m unittest cv.tests.test_dataset -v`: **10/10 passed**.
- `.\.venv\Scripts\python.exe -B -m unittest discover -s cv/tests -v`: **85/85 passed**, no failures/errors/skips (unittest runtime 2.277 s).
- Independent stdin probe below: **19 named checks passed**, including **500 deterministic oracle cases** (seed 20261128). The low-severity defect is an asserted reproduction, not a silently passing valid-input test.
- Mixed case: one verified correct decision, one confident duplicate, one confident phantom, one decision on unknown truth, and one unknown prediction: verified resolved precision **1/4**, resolved FP **2**, unverifiable resolved **1**, recall **1**, resolved attempt coverage **2/3**, correct/all labels **1/3**.
- Uneven clips: decision-weighted precision **1/3**, resolution rate **3/4**, attempt coverage **3/4**, unknown rate **1/4**. Review time **16/110**, rather than an average of clip percentages.
- A perfect annotated two-second interval in a 100-second clip returns recall/precision **1**, alongside review fraction **0.02**, `fully_reviewed=False`, and one excluded outside prediction. Partial FP/min remains undefined.
- Empty predictions on positive labels return recall/coverage **0** and resolved precision **null**; empty negatives and empty summaries return undefined metrics, not perfect scores.
- CLI control flow was executed with in-memory path reads/output (no files created), retaining real dataset/result validation. Provisional and pending annotations were rejected without the development flag; human-reviewed fixture metadata and explicit provisional mode returned empty-output metrics as above; a missing split was rejected. The human-reviewed case was synthetic metadata for gate testing, not a human annotation or accuracy claim.

## Source inference and limits

The four requested files agree on denominators. Unknown truth stays in all-attempt recall/coverage; an unknown prediction can detect an attempt but cannot verify its outcome. Resolved coverage counts decisions, including wrong or unverifiable ones; it must be read with verified precision. Summaries pool counts and durations before division.

The evaluator emits measurements; it has no automated acceptance/pass decision. CLI exit 0 means a report was generated, never that accuracy thresholds passed. `null` precision must remain unavailable in downstream acceptance. Partial recall is scoped to reviewed intervals: visible review fractions and full-review counts support the documented restriction, but cannot establish an inventory of unreviewed/offscreen attempts. Human provenance is a declaration in annotation metadata, not something code independently authenticates. Docs correctly retain provisional assistant labels and development-owned annotation, and state that the product remains unqualified. No uploader labeling was requested.

## Checkout and preservation

Actual cwd: `C:\dev\CourtVision`. HEAD before and after checks: `fd61bf57626e67e6cac0daa9e8a96b577d150910`.
Git initially refused ownership; subsequent reads used command-scoped `-c safe.directory=C:/dev/CourtVision`, without config writes.

SHA-256, unchanged before/after execution:

| File | SHA-256 |
| --- | --- |
| `cv/src/dataset.py` | `ede61288f384a490679bd25ef4eb34cd78ff815027429e1dfb8c597ff385ab94` |
| `cv/tests/test_dataset.py` | `1a27522d3be0ca36a93981d346b4c9210169da716d0f59f927f9263de63ee6b2` |
| `docs/AUTOMATIC_ANALYSIS.md` | `747b5e71d17fa7321e84226c712e372919862df8e48024af2dcac0b02a027b1c` |
| `docs/DATASET.md` | `3c1a652257f3326b1778a8b17fc5b6e9c8be07c3a149bd51923299a6897f1b25` |

All **518 readable tracked-dirty/untracked file hashes** in the baseline were rechecked: **0 changed or removed** before writing this report. Five additional files appeared concurrently under existing evidence paths; QA did not create or modify them. No existing evidence was rewritten. The only persistent QA workspace write is this report.

<details>
<summary>Exact independent stdin probe (run with the existing Python and -B)</summary>

Set the two process environment variables above, then pipe this Python to `.\.venv\Scripts\python.exe -B -`:

```python
import copy, contextlib, io, json, math, random, sys
from pathlib import Path
from unittest.mock import patch
from cv.src import dataset as d
from cv.src.contract import counts
from cv.tests.test_dataset import label
checks=[]
def eq(name, actual, expected):
    assert actual == expected, (name,actual,expected)
    checks.append(name)
def event(i,t,o): return dict(id=str(i),contact_seconds=t,outcome=o)
def fixture(outcomes,duration=10,review=None):
    a=label()
    a["duration_seconds"]=duration
    a["reviewed_intervals"]=review or [[0,duration]]
    a["fully_reviewed"]=review is None
    a["attempts"]=[dict(id=str(i),contact_window=[2+i*2,2+i*2],outcome=o,visibility_tags=[],occlusion_tags=[]) for i,o in enumerate(outcomes)]
    return a
a=fixture(["made","unknown","missed"])
r=d.score_clip(a,[event(0,2,"made"),event(1,2,"made"),event(2,4,"made"),event(3,6,"unknown"),event(4,9,"missed")])
eq("mixed numerator, denominator, duplicate, phantom, unverified truth", (r["verified_resolved_precision"],r["resolved_predictions"],r["resolved_false_positives"],r["unverifiable_resolved_predictions"]), (1/4,4,2,1))
eq("unknown truth and unknown prediction retained in recall and coverage",(r["recall"],r["resolved_attempt_coverage"],r["correct_over_all_labeled"]),(1,2/3,1/3))
for outcomes in (["made","unknown","missed"],[]):
    r=d.score_clip(fixture(outcomes),[])
    eq("empty predictions undefined precision "+str(outcomes),r["verified_resolved_precision"],None)
    eq("empty predictions recall "+str(outcomes),r["recall"],0 if outcomes else None)
    eq("empty predictions coverage "+str(outcomes),r["resolved_attempt_coverage"],0 if outcomes else None)
eq("empty summary undefined metrics",[d.summarize([])[k] for k in ("verified_resolved_precision","recall","resolved_attempt_coverage","reviewed_fraction")],[None]*4)
full=d.score_clip(fixture(["made"]),[event(0,2,"made")])
part=d.score_clip(fixture(["made","unknown","missed"],duration=100,review=[[1,7]]),[event(0,2,"missed"),event(1,4,"made"),event(2,6,"unknown"),event(3,50,"made")])
s=d.summarize([full,part])
eq("decision weighted summary",(s["verified_resolved_precision"],s["prediction_resolution_rate"],s["resolved_attempt_coverage"],s["unknown_rate"]),(1/3,3/4,3/4,1/4))
eq("duration weighted review fraction",(s["reviewed_fraction"],s["fully_reviewed_clips"],part["predictions_excluded"],part["false_positives_per_minute"]),(16/110,1,1,None))
partial_perfect=d.score_clip(fixture(["made"],duration=100,review=[[1,3]]),[event(0,2,"made"),event(1,50,"made")])
eq("perfect interval scores preserve missing coverage",(partial_perfect["recall"],partial_perfect["verified_resolved_precision"],partial_perfect["reviewed_fraction"],partial_perfect["fully_reviewed"]),(1,1,.02,False))
# Separated exact-contact windows make one-to-one expectations independent of matcher internals.
rng=random.Random(20261128)
for case in range(500):
    truth=[rng.choice(["made","missed","unknown"]) for _ in range(rng.randrange(1,8))]
    aa=fixture(truth,duration=30)
    ev=[]; correct=matched=matched_resolved=resolved=resolved_fp=unverified=unknown=0
    for i,o in enumerate(truth):
        predictions=[rng.choice(["made","missed","unknown"]) for _ in range(rng.randrange(4))]
        if predictions:
            matched+=1; matched_resolved+=predictions[0]!="unknown"
            correct+=o!="unknown" and predictions[0]==o
            unverified+=o=="unknown" and predictions[0]!="unknown"
            resolved_fp+=sum(p!="unknown" for p in predictions[1:])
        for p in predictions: ev.append(event(len(ev),2+i*2,p))
    for _ in range(rng.randrange(4)):
        p=rng.choice(["made","missed","unknown"]); ev.append(event(len(ev),29,p)); resolved_fp+=p!="unknown"
    resolved=sum(e["outcome"]!="unknown" for e in ev)
    rr=d.score_clip(aa,ev)
    assert (rr["tp"],rr["fn"],rr["fp"],rr["resolved_false_positives"],rr["unverifiable_resolved_predictions"]) == (matched,len(truth)-matched,len(ev)-matched,resolved_fp,unverified)
    assert rr["verified_resolved_precision"]==(correct/resolved if resolved else None)
    assert rr["recall"]==matched/len(truth)
    assert rr["resolved_attempt_coverage"]==matched_resolved/len(truth)
checks.append("500 seeded oracle cases")
# Exercise main() and real result validation using in-memory files, with no filesystem writes.
def cli(a,ev,allow=False,split="dev"):
    result={"schema_version":1,**{k:"a"*64 for k in ("video_sha256","model_sha256","config_sha256","code_sha256")},"timebase":{"duration_seconds":a["duration_seconds"]},"events":[dict(e,start_seconds=e["contact_seconds"],end_seconds=e["contact_seconds"],evidence=[{"status":"observed"}]) for e in ev],"summary":counts(ev)}
    reads={"labels.jsonl":json.dumps(a),"result.json":json.dumps(result)}
    class Sink(io.StringIO):
        def close(self): pass
    sink=Sink()
    argv=["dataset","--labels","labels.jsonl","--predictions","result.json","--split",split,"--output","report.json"]+(["--allow-provisional"] if allow else [])
    def read(p,*args,**kw): return reads[str(p)]
    with patch.object(sys,"argv",argv),patch.object(Path,"read_text",read),patch.object(Path,"open",return_value=sink) as opened,patch.object(d,"sha256",return_value="b"*64),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        try: d.main()
        except SystemExit as e: return e.code,None,opened.call_count
    return 0,json.loads(sink.getvalue()),opened.call_count
eq("CLI rejects provisional labels without flag",cli(label(),[])[::2],(2,0))
eq("CLI rejects pending labels without flag",cli(dict(label(),review_status="pending"),[])[::2],(2,0))
code,out,writes=cli(label(),[],True)
eq("CLI development empty output is not perfect",(code,out["provisional"],out["summary"]["recall"],out["summary"]["verified_resolved_precision"]),(0,True,0,None))
code,out,writes=cli(dict(label(),review_status="human_reviewed"),[])
eq("CLI human label path empty output is not perfect",(code,out["provisional"],out["summary"]["recall"],out["summary"]["verified_resolved_precision"]),(0,False,0,None))
eq("CLI selected split without labels rejected",cli(label(),[],True,"test")[::2],(2,0))
# Existing validation defect, separate from the new arithmetic.
bad=dict(label(),fully_reviewed="false")
d.validate_dataset([bad])
rr=d.score_clip(bad,[event(0,9,"made")])
try: d.summarize([rr])
except TypeError: summary_error="TypeError"
else: summary_error=None
eq("nonboolean full-review flag accepted and summary crashes",(rr["false_positives_per_minute"],summary_error),(6.0,"TypeError"))
print(json.dumps({"checks":checks,"named_checks":len(checks),"oracle_cases":500,"validation_defect":{"fully_reviewed":"false","fp_per_minute":rr["false_positives_per_minute"],"summary_error":summary_error}},indent=2))
```
</details>


## Follow-up verification — 2026-11-28

**Disposition: original P3 / Low finding fixed in the current dirty tree.** The original finding and reproduction above are preserved as historical evidence; that reproduction now stops at `validate_dataset()` with `ValueError: fully_reviewed must be a boolean`. No new finding from this scoped follow-up.

### Execution evidence

Actual cwd `C:/dev/CourtVision`; HEAD remains `fd61bf57626e67e6cac0daa9e8a96b577d150910`. Existing clean CPU Python: `data/production-clean-venv-2026-11-27/Scripts/python.exe`, Python 3.12.14. Process-only `SystemRoot` and `windir` set to `C:/Windows`; all Python commands use `-B`. No installs or product edits.

- `python -B -m unittest cv.tests.test_dataset tests.test_game_baseline -v`: **17/17 passed**, 0.024 s unittest runtime.
- Independent malformed-flag probe: **24/24 calls rejected with the precise ValueError**, using both `validate_dataset([a])` and `score_clip(a, [phantom])` for each of `"false"`, `"true"`, `""`, `0`, `1`, `-1`, `0.0`, `1.0`, `None`, `[]`, `{}`, `[False]`. Both actual booleans validate and complete score/summarize calls successfully.
- Reexecuted the exact valid-input section of the original stdin probe above, stopping before its historical defect block: **18 named checks passed**, including **500 deterministic oracle cases**. This includes denominators, uneven pooled summaries, partial scope, empty output and CLI behavior. The earlier 85-test run remains historical evidence; it was not repeated here.

Minimal updated reproduction (pipe to the clean Python with `-B -`):

```python
from cv.tests.test_dataset import label
from cv.src.dataset import validate_dataset, score_clip
for flag in ("false", "true", "", 0, 1, -1, 0.0, 1.0, None, [], {}, [False]):
    a = dict(label(), fully_reviewed=flag)
    for call in (lambda: validate_dataset([a]), lambda: score_clip(a, [])):
        try:
            call()
        except ValueError as error:
            assert str(error) == "fully_reviewed must be a boolean"
        else:
            raise AssertionError(repr(flag))
```

### Detector comparison: saved-evidence review

Read-only inspection of `local-detector-2026-11-28/report.md`, `comparison.json`, the indexed artifacts, and comparison/reporting source. **No training or inference rerun.** Independently rehashed **227 indexed files**, including cached/checkpoint weights and utility/recipe/evidence: all SHA-256 and byte lengths match. No reserved-test image was opened. Saved shipped/candidate batch records match exactly: **16 batches, 32 unique filenames**, each declared validation filename once, shape `[2,3,640,640]`, and equal recorded tensor hashes. This verifies consistency of recorded inputs, not a fresh observation of model execution. Four aggregate AP means agree with the two class rows within 1e-8.

| Class / metric | Shipped | Candidate |
| --- | ---: | ---: |
| Basketball, 25 boxes: AP50 | 0.573755302 | 0.468908085 |
| Basketball: AP50–95 | 0.163813473 | 0.210622992 |
| Hoop, 28 boxes: AP50 | 0.965000000 | 0.913043365 |
| Hoop: AP50–95 | 0.476731061 | 0.419144397 |
| Two-class aggregate mAP50 | 0.769377651 | 0.690975725 |
| Two-class aggregate mAP50–95 | 0.320272267 | 0.314883695 |

The headline improvement is **basketball box AP50–95 only** (+0.046809519); basketball AP50 and both aggregate AP metrics decrease. AP measures box detection across confidence thresholds; it does not measure shot attempts or made/missed outcomes. Report correctly labels per-class results, separately labels two-class aggregates, calls P/R a best-F1 operating point, and recommends keeping shipped weights. Small development validation, checkpoint selection on that validation, and unestablished shipped-model training provenance prevent clean held-out generalization claims. No shot accuracy or owner-footage qualification follows.

**Source inference:** the comparison utility hashes normalized tensors, checks identical batches and exact validation inventory, filters class IDs 0/1, and emits class metrics. Archived-source reporting changes serialize scalar values before creating output and retain the failed earlier comparison. These source checks and saved training counters do not independently prove training execution or reserved-test non-use in the earlier run; those remain recorded experiment evidence.

### Final checked hashes and preservation

SHA-256 below matched before and after QA execution:

| File | SHA-256 |
| --- | --- |
| `cv/src/dataset.py` | `7cd7e11dc4bef75fa7ca34f4d0e856e2e4a993b1dffa7111c98310de720a2a76` |
| `cv/tests/test_dataset.py` | `b62acf3751c1820b5a1bc9e2b1372d6a33de8c3e281d98db28e5de062bdd9c52` |
| `docs/DATASET.md` | `3c1a652257f3326b1778a8b17fc5b6e9c8be07c3a149bd51923299a6897f1b25` |
| `docs/AUTOMATIC_ANALYSIS.md` | `747b5e71d17fa7321e84226c712e372919862df8e48024af2dcac0b02a027b1c` |
| `tests/test_game_baseline.py` | `13f095dd1c393dfc4a40ff6e2194ea7d570001ccbeb7bde017d541cf4fd6f938` |
| `tools/local_detector_pilot.py` | `7dfdef243bc785ba22600f465c41a09f02e28605016bf685e13def03b8b806dc` |
| `tests/test_local_detector_pilot.py` | `8c55ad1d9173f3c833da662d388c0a461ec2c8b3c1ecf55ce21e660d6105cb27` |
| `local-detector-2026-11-28/report.md` | `bc2870ed73986258b4547c892e8f93a3e8676985e6da89a25caa98e991bc43d7` |
| `local-detector-2026-11-28/comparison.json` | `847f079e6d1a8c7e5a76f924ddfcb16a548750f5297ecc537ef43396f23114ff` |

All **540 baseline tracked-dirty/untracked file hashes** remained unchanged or present before appending this follow-up. One concurrent new file, `selective-analysis-worker-2026-11-28.json`, was observed and left untouched. The only QA workspace write is this append; original report bytes are preserved as a prefix. No commits, deployments, paid execution, external messaging, experiment edits, or new tasks.
