import contextlib
import io
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from cv.src.contract import sha256
from tools import preflight


class PreflightTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.model = self.root / "model.pt"
        self.model.write_bytes(b"synthetic test model")
        for name, value in (("MODEL", self.model), ("MODEL_SHA256", sha256(self.model))):
            mock = patch.object(preflight, name, value)
            mock.start()
            self.addCleanup(mock.stop)
        self.data = self.root / "data"

    def run_cli(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), patch.dict(os.environ, {"COURTVISION_ACCESS_TOKEN": "secret-test-token"}):
            code = preflight.main(["--data-dir", str(self.data)])
        self.assertNotIn("secret-test-token", output.getvalue())
        self.assertNotIn(str(self.root), output.getvalue())
        self.assertIn("cannot prove a live worker", output.getvalue())
        return code, output.getvalue()

    def test_success_fresh_directory_without_database_creation(self):
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(list(self.data.iterdir()), [])

    def test_missing_and_corrupt_model(self):
        self.model.unlink()
        code, output = self.run_cli()
        self.assertEqual(code, 1)
        self.assertIn("missing or unreadable", output)
        self.model.write_bytes(b"corrupt")
        code, output = self.run_cli()
        self.assertEqual(code, 1)
        self.assertIn("hash mismatch", output)
        self.assertEqual(self.model.read_bytes(), b"corrupt")

    def test_unwritable_directory_redacts_os_error(self):
        # Deterministic across Windows and elevated Unix test users.
        with patch.object(preflight.tempfile, "TemporaryFile", side_effect=PermissionError("secret-test-token")):
            code, output = self.run_cli()
        self.assertEqual(code, 1)
        self.assertIn("FAIL data", output)

    def test_data_path_is_file(self):
        self.data.write_bytes(b"owner data")
        self.assertEqual(self.run_cli()[0], 1)
        self.assertEqual(self.data.read_bytes(), b"owner data")

    def test_invalid_database_preserved(self):
        self.data.mkdir()
        database = self.data / "courtvision.sqlite3"
        database.write_bytes(b"not a SQLite database")
        code, output = self.run_cli()
        self.assertEqual(code, 1)
        self.assertIn("FAIL database", output)
        self.assertEqual(database.read_bytes(), b"not a SQLite database")

    def test_foreign_key_violation_preserved(self):
        self.data.mkdir()
        database = self.data / "courtvision.sqlite3"
        with contextlib.closing(sqlite3.connect(database)) as db:
            db.executescript("CREATE TABLE parent(id PRIMARY KEY); CREATE TABLE child(id REFERENCES parent(id)); INSERT INTO child VALUES(1);")
        before = database.read_bytes()
        code, output = self.run_cli()
        self.assertEqual(code, 1)
        self.assertIn("foreign key violations", output)
        self.assertEqual(database.read_bytes(), before)

    def test_wal_database_checked_without_changing_data(self):
        self.data.mkdir()
        database = self.data / "courtvision.sqlite3"
        db = sqlite3.connect(database)
        self.addCleanup(db.close)
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("CREATE TABLE parent(id PRIMARY KEY); CREATE TABLE child(id REFERENCES parent(id));")
        db.execute("INSERT INTO child VALUES(1)")
        db.commit()
        wal = Path(str(database) + "-wal")
        before = (database.read_bytes(), wal.read_bytes())
        code, output = self.run_cli()
        self.assertEqual(code, 1)  # Violation exists only in committed WAL pages.
        self.assertIn("foreign key violations", output)
        self.assertEqual((database.read_bytes(), wal.read_bytes()), before)
        db.execute("DELETE FROM child")
        db.commit()
        before = (database.read_bytes(), wal.read_bytes())
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual((database.read_bytes(), wal.read_bytes()), before)


if __name__ == "__main__":
    unittest.main()
