# Local single-user operations

Run from `C:/dev/CourtVision` with the existing Python environment. This procedure
is for one person on their computer and trusted private LAN. Keep Modal disabled.

## Before starting

Set the same **absolute** `COURTVISION_DATA` in both API and worker PowerShell
windows; environment changes in one window do not update another. `.env` is not
automatically loaded. The default is the repository's `data` directory.

```powershell
$env:COURTVISION_DATA = 'C:/path/to/your/courtvision-data'
.\.venv\Scripts\python.exe -m tools.preflight
$LASTEXITCODE
```

Exit 0 means the pinned E-BARD SHA256 matches, a temporary file could be written
and removed, and an existing SQLite database passed integrity and foreign key
checks. Exit 1 means a check failed; follow its diagnostic before starting.
No network calls, downloads or model loading occur. Missing weights must be
installed separately following [model instructions](../cv/models/README.md).
Do not overwrite unexpected weights without preserving and investigating them.

The check creates a missing data directory but never initializes a database.
`--data-dir C:/path/to/isolated-data` overrides the environment for this check
only; it does not configure the API or worker. Diagnostics omit paths, database
contents, exception details and tokens. The write probe is exclusive and temporary.
SQLite opens with `mode=ro`, includes committed WAL data, and runs no migrations,
repairs or resets. SQLite may maintain shared-memory (`-shm`) bookkeeping while
reading a WAL database; the database and WAL contents are not written by this tool.
For a stable maintenance check, stop both processes first.

A pass cannot prove that a worker is running, the model can execute, videos are
playable, disk space is sufficient for the next job, or a phone is ready.
`/health` is API liveness only. Use a separate API/worker smoke run on isolated
data and physical-phone acceptance for those checks. See [release scope and
evidence](PRODUCTION.md); offline checks do not establish release readiness.

For private LAN access, set `COURTVISION_ACCESS_TOKEN` in the API shell before
starting it, and enter that same token in the phone app. Do not put tokens in
commands committed to Git, screenshots, logs or task comments. Verify unauthenticated
data requests are rejected. The token does not encrypt HTTP traffic: restrict
access to the trusted private network and host firewall. No public hosting is
authorized. Start the API and CPU worker using [the runbook](RUNBOOK.md).

## Backup and restore

1. Record the code revision (`git rev-parse HEAD`), preserve the exact local
   changes and pinned model, and record the selected absolute data directory.
2. Stop **both API and worker** and verify both processes have exited. Stop phone
   requests too. A backup made while writes continue is not this procedure.
3. Copy the **entire data directory** to a new, unused backup directory. Include
   `courtvision.sqlite3`, any `-wal` and `-shm` files, videos, jobs and results.
   WAL means SQLite's write-ahead log: committed changes can still be there rather
   than in the main database file. Copying just SQLite also loses original videos.
   Never merge into or overwrite an existing backup; retain the source intact.
4. Restore that full copy to another new, unused directory. Set `COURTVISION_DATA`
   to this restored absolute path in both shells. Run preflight against it.
5. Start API and CPU worker on the restored copy. Open saved sessions, play and
   seek original media, and verify saved review events and revision. Check a
   disposable review save/reopen if needed; it changes the restored copy.
   A passing SQLite check alone does not verify media or review behavior.

The coordinator already rehearsed recovery on stopped isolated smoke data; see
[the recorded evidence](evidence/production-recovery-2026-11-27.json). This does
not authorize touching normal data or overwriting backups.

## Code rollback

Stop both processes. Preserve the current code and full quiescent data backup
before rollback. Use the preserved known revision **and its saved local changes**
in a separate checkout, with its compatible dependencies and pinned model. Restore
the matching full data backup to a fresh directory; do not pair older code with
an assumed-compatible newer database or reset the owner's working tree. Run
preflight, then verify media and reviews as above before resuming private use.
Keep the original code/data and backups until recovery is accepted. No production
deployment, migration or paid execution is part of this procedure.
