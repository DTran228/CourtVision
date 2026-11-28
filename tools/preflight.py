"""Offline checks before starting the local API and CPU worker."""
import argparse
import os
from pathlib import Path
import sqlite3
import tempfile

from cv.src.contract import MODEL_SHA256, sha256


ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "cv/models/ebard-yolov8n.pt"


def check_model():
    try:
        if sha256(MODEL) != MODEL_SHA256:
            return "FAIL model: hash mismatch; preserve this file and obtain the pinned E-BARD model (cv/models/README.md)."
    except OSError:
        return "FAIL model: missing or unreadable; install the pinned E-BARD model (cv/models/README.md)."
    return "OK model: pinned SHA256 matches."


def check_data(root):
    try:
        root.mkdir(parents=True, exist_ok=True)
        # Exclusive random name; never open or replace an owner's file.
        with tempfile.TemporaryFile(dir=root) as probe:
            probe.write(b"CourtVision preflight\n")
            probe.flush()
            os.fsync(probe.fileno())
    except OSError:
        return "FAIL data: cannot create/write/remove a temporary probe; check COURTVISION_DATA, permissions and free disk."
    return "OK data: temporary write probe completed and removed."


def check_database(root):
    path = root / "courtvision.sqlite3"
    try:
        if not path.exists():
            return "OK database: absent; first API/worker start will initialize it."
        # Do not use Store: its constructor creates tables and changes journal mode.
        # mode=ro includes committed WAL data; immutable=1 would ignore that WAL.
        db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)
        try:
            db.execute("PRAGMA query_only=ON")
            if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                return "FAIL database: integrity check failed; stop both processes and investigate a full backup; do not reset data."
            if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
                return "FAIL database: foreign key violations; stop both processes and investigate a full backup; do not reset data."
        finally:
            db.close()
    except (OSError, sqlite3.Error):
        return "FAIL database: cannot read/check SQLite; check permissions, locks and a full backup; do not reset data."
    return "OK database: read-only integrity and foreign key checks passed."


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, help="Override COURTVISION_DATA for this check only")
    args = parser.parse_args(argv)
    root = args.data_dir if args.data_dir is not None else Path(os.environ.get("COURTVISION_DATA", ROOT / "data"))
    messages = [check_model(), check_data(root), check_database(root)]
    for message in messages:
        print(message)
    print("Scope: offline checks only; cannot prove a live worker, phone readiness or release readiness.")
    return int(any(message.startswith("FAIL") for message in messages))


if __name__ == "__main__":
    raise SystemExit(main())
