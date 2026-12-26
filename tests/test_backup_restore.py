"""SEREBO-BB-03: backup, recovery and preservation tests (T01-T16)."""
import hashlib
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import serebo
import serebo_blackbox as bb
from tests.test_hash_v2 import make_v1_box
from serebo_blackbox import serebo_api as api


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def contents(path):
    conn = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    schema = conn.execute(
        "select type, name, sql from sqlite_master order by name").fetchall()
    data = {t: conn.execute("select * from %s order by 1" % t).fetchall()
            for t in ("datalog", "blockchain")}
    integrity = conn.execute("pragma integrity_check").fetchone()[0]
    conn.close()
    return schema, data, integrity


class BackupRestoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src = os.path.join(self.tmp.name, "blackbox.sdb")
        self.bak = os.path.join(self.tmp.name, "backup.sdb")
        self.dst = os.path.join(self.tmp.name, "restored.sdb")

    def make_mixed(self):
        make_v1_box(self.src, 2)                 # genuine-format v1 rows
        db = bb.connectDB(self.src)
        bb.insertText(db, "v2 record", "mixed")
        db.conn.close()

    # T01/T05/T16
    def test_backup_consistent_source_unmodified(self):
        self.make_mixed()
        before = digest(self.src)
        bb.backup(self.src, self.bak)
        self.assertEqual(digest(self.src), before)
        self.assertEqual(contents(self.src), contents(self.bak))
        self.assertEqual(contents(self.bak)[2], "ok")

    # T02/T03
    def test_journal_modes(self):
        for mode in ("delete", "wal"):
            with self.subTest(mode=mode):
                self.make_mixed()
                conn = sqlite3.connect(self.src)
                self.assertEqual(conn.execute(
                    "pragma journal_mode=%s" % mode).fetchone()[0], mode)
                conn.close()
                bb.backup(self.src, self.bak)
                self.assertEqual(serebo.auditIntegrity(self.bak)["status"],
                                 "PASS")
                os.remove(self.src); os.remove(self.bak)
                for suffix in ("-wal", "-shm"):
                    if os.path.exists(self.src + suffix):
                        os.remove(self.src + suffix)

    # T04
    def test_backup_with_active_connection(self):
        db = bb.connectDB(self.src)
        bb.insertText(db, "active", "connection open")
        bb.backup(self.src, self.bak)            # db still open
        db.conn.close()
        self.assertEqual(serebo.auditIntegrity(self.bak)["status"], "PASS")

    # T06-T12
    def test_restore_mixed_insert_audit(self):
        self.make_mixed()
        bb.backup(self.src, self.bak)
        bb.restore(self.bak, self.dst)
        self.assertEqual(contents(self.src), contents(self.dst))
        result = serebo.auditIntegrity(self.dst)
        self.assertEqual(result["status"], "PASS")
        self.assertIn("1", result["hash_versions"])   # v1 preserved
        self.assertIn("2", result["hash_versions"])   # v2 preserved
        db = bb.connectDB(self.dst)
        bb.insertText(db, "after restore", "T11")
        db.conn.close()
        self.assertEqual(serebo.auditIntegrity(self.dst)["status"], "PASS")

    def test_restore_v1_only_and_v2_only(self):
        make_v1_box(self.src, 2)
        bb.backup(self.src, self.bak)
        bb.restore(self.bak, self.dst)
        self.assertEqual(serebo.auditIntegrity(self.dst)["status"], "PASS")
        os.remove(self.src); os.remove(self.bak); os.remove(self.dst)
        db = bb.connectDB(self.src)
        bb.insertText(db, "v2 only", "x")
        db.conn.close()
        bb.backup(self.src, self.bak)
        bb.restore(self.bak, self.dst)
        self.assertEqual(serebo.auditIntegrity(self.dst)["status"], "PASS")

    # T13/T14/T15
    def test_existing_destination_safe_failure(self):
        self.make_mixed()
        with open(self.bak, "w") as handle:
            handle.write("existing")
        with self.assertRaises(bb.BackupError):
            bb.backup(self.src, self.bak)
        with open(self.bak) as handle:
            self.assertEqual(handle.read(), "existing")
        bb.backup(self.src, self.dst)
        with self.assertRaises(bb.BackupError):
            bb.restore(self.dst, self.src)       # would overwrite source

    def test_invalid_source_and_backup(self):
        with self.assertRaises(bb.BackupError):
            bb.backup(os.path.join(self.tmp.name, "missing.sdb"), self.bak)
        self.assertFalse(os.path.exists(self.bak))
        with open(self.src, "w") as handle:
            handle.write("not a database")
        with self.assertRaises(bb.BackupError):
            bb.backup(self.src, self.bak)
        with self.assertRaises(bb.BackupError):
            bb.restore(self.src, self.dst)
        self.assertFalse(os.path.exists(self.bak))
        self.assertFalse(os.path.exists(self.dst))

    def test_same_path_and_bad_directory(self):
        self.make_mixed()
        with self.assertRaises(bb.BackupError):
            bb.backup(self.src, self.src)
        with self.assertRaises(bb.BackupError):
            bb.backup(self.src, os.path.join(self.tmp.name, "nope", "b.sdb"))
        leftovers = [f for f in os.listdir(self.tmp.name)
                     if f.startswith(".serebo-")]
        self.assertEqual(leftovers, [])

    # BB-03-C01-01: concurrent destination creation is not overwritten
    def test_concurrent_destination_not_overwritten(self):
        self.make_mixed()
        original_validate = api._validate_blackbox
        calls = []

        def racing_validate(path, role):
            calls.append(role)
            if role.endswith("result"):
                # Another process creates the destination just before
                # publication.
                with open(self.bak, "w") as handle:
                    handle.write("concurrent")
            return original_validate(path, role)

        api._validate_blackbox = racing_validate
        try:
            with self.assertRaises(bb.BackupError):
                bb.backup(self.src, self.bak)
        finally:
            api._validate_blackbox = original_validate
        with open(self.bak) as handle:
            self.assertEqual(handle.read(), "concurrent")
        self.assertEqual([f for f in os.listdir(self.tmp.name)
                          if f.startswith(".serebo-")], [])

    # BB-03-C01-02: public restore verifies SEREBO integrity pre-publish
    def test_public_restore_tampered_backup_not_published(self):
        self.make_mixed()
        bb.backup(self.src, self.bak)
        conn = sqlite3.connect(self.bak)   # SQLite-valid, SEREBO-tampered
        conn.execute("update datalog set data='forged' where ID=1")
        conn.commit(); conn.close()
        before = digest(self.bak)
        result = serebo.restore(self.bak, self.dst)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["Audit"], "FAIL")
        self.assertFalse(os.path.exists(self.dst))
        self.assertEqual(digest(self.bak), before)   # source preserved
        self.assertEqual([f for f in os.listdir(self.tmp.name)
                          if f.startswith(".serebo-")], [])

    def test_public_restore_valid_versions(self):
        self.make_mixed()
        bb.backup(self.src, self.bak)
        result = serebo.restore(self.bak, self.dst)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["Audit"], "PASS")
        before = digest(self.dst)
        self.assertEqual(serebo.auditIntegrity(self.dst)["status"], "PASS")
        self.assertEqual(digest(self.dst), before)   # audit read-only


if __name__ == "__main__":
    unittest.main()
