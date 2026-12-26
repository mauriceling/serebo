"""SEREBO-BB-04: atomic insertion and concurrency safety tests."""
import hashlib
import os
import sqlite3
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import serebo
import serebo_blackbox as bb

TABLES = ("datalog", "blockchain", "hash_digests", "eventlog",
          "eventlog_datamap")


def counts(path):
    conn = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    result = {t: conn.execute("select count(*) from %s" % t).fetchone()[0]
              for t in TABLES}
    conn.close()
    return result


class AtomicInsertTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bbpath = os.path.join(self.tmp.name, "blackbox.sdb")
        self.db = bb.connectDB(self.bbpath)
        bb.insertText(self.db, "seed", "seed")

    def tearDown(self):
        self.db.conn.close()

    def test_normal_recording_complete(self):
        before = counts(self.bbpath)
        bb.insertText(self.db, "second", "normal")
        after = counts(self.bbpath)
        self.assertEqual(after["datalog"], before["datalog"] + 1)
        self.assertEqual(after["blockchain"], before["blockchain"] + 1)
        self.assertEqual(after["hash_digests"], before["hash_digests"] + 24)
        self.assertEqual(after["eventlog"], before["eventlog"] + 1)
        self.assertEqual(after["eventlog_datamap"],
                         before["eventlog_datamap"] + 3)

    def test_failure_at_each_stage_rolls_back(self):
        stages = ("_insertData1A", "_insertData2", "_insertData3",
                  "_insertData4", "_insertData5", "_insertData6")
        for stage in stages:
            with self.subTest(stage=stage):
                before = counts(self.bbpath)
                original = getattr(self.db, stage)

                def boom(*args, **kwargs):
                    raise RuntimeError("injected failure at " + stage)

                setattr(self.db, stage, boom)
                try:
                    with self.assertRaises(RuntimeError):
                        self.db.insertData("doomed", "failure injection")
                finally:
                    setattr(self.db, stage, original)
                self.assertFalse(self.db.conn.in_transaction)
                self.assertEqual(counts(self.bbpath), before)
                # Post-failure recovery: next recording works and audits.
                bb.insertText(self.db, "recovery " + stage, "after failure")
                self.assertEqual(
                    serebo.auditIntegrity(self.bbpath)["status"], "PASS")

    def test_invalid_mode_rejected_without_modification(self):
        with open(self.bbpath, "rb") as handle:
            before = hashlib.sha256(handle.read()).hexdigest()
        for mode in ("bogus", "", None, 42):
            with self.assertRaises(ValueError):
                self.db.insertData("x", "y", mode=mode)
        with open(self.bbpath, "rb") as handle:
            self.assertEqual(hashlib.sha256(handle.read()).hexdigest(),
                             before)

    def test_caller_transaction_savepoint(self):
        # Caller holds a transaction with its own write; a failed
        # recording rolls back only itself, a successful one does not
        # commit the caller's transaction.
        self.db.cur.execute("begin immediate")
        self.db.cur.execute(
            "insert into systemdata (dtstamp, key, value) "
            "values ('t', 'caller', 'kept')")
        before = counts(self.bbpath)
        original = self.db._insertData5
        self.db._insertData5 = lambda *a, **k: (_ for _ in ()).throw(
            RuntimeError("injected"))
        try:
            with self.assertRaises(RuntimeError):
                self.db.insertData("doomed", "savepoint")
        finally:
            self.db._insertData5 = original
        self.assertTrue(self.db.conn.in_transaction)
        bb.insertText(self.db, "inside caller txn", "savepoint")
        self.assertTrue(self.db.conn.in_transaction)
        self.db.conn.commit()
        after = counts(self.bbpath)
        self.assertEqual(after["datalog"], before["datalog"] + 1)
        conn = sqlite3.connect(self.bbpath)
        self.assertEqual(conn.execute(
            "select value from systemdata where key='caller'"
        ).fetchone()[0], "kept")
        conn.close()
        self.assertEqual(serebo.auditIntegrity(self.bbpath)["status"],
                         "PASS")

    def test_concurrent_writers(self):
        self.db.conn.close()
        errors = []

        def writer(n):
            try:
                db = bb.connectDB(self.bbpath)
                for i in range(10):
                    bb.insertText(db, "writer %d record %d" % (n, i),
                                  "concurrent")
                db.conn.close()
            except BaseException as exc:  # noqa: BLE001 - reported below
                errors.append(exc)

        threads = [threading.Thread(target=writer, args=(n,))
                   for n in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        final = counts(self.bbpath)
        self.assertEqual(final["datalog"], 41)
        self.assertEqual(final["blockchain"], 41)
        self.assertEqual(final["hash_digests"], 41 * 24)
        # Sequential parent linkage, no forks.
        conn = sqlite3.connect(self.bbpath)
        parents = [r[0] for r in conn.execute(
            "select p_ID from blockchain order by c_ID")]
        conn.close()
        self.assertEqual(parents, list(range(0, 41)))
        self.assertEqual(serebo.auditIntegrity(self.bbpath)["status"],
                         "PASS")
        self.db = bb.connectDB(self.bbpath)  # for tearDown

    # BB-04-C01-02: failure after partial writes within compound stages
    def test_partial_stage_rollback(self):
        # executemany is the second write in _insertData2 (digests),
        # _insertData5 (digests) and _insertData6 (datamap); failing the
        # nth executemany leaves earlier SQL writes to be rolled back.
        for fail_at in (1, 2, 3):
            with self.subTest(fail_at_executemany=fail_at):
                before = counts(self.bbpath)
                real_cur = self.db.cur
                state = {"n": 0}

                class CursorProxy:
                    def __getattr__(self, name):
                        return getattr(real_cur, name)

                    def executemany(self, sql, rows):
                        state["n"] += 1
                        if state["n"] == fail_at:
                            raise RuntimeError("partial-stage failure")
                        return real_cur.executemany(sql, rows)

                self.db.cur = CursorProxy()
                try:
                    with self.assertRaises(RuntimeError):
                        self.db.insertData("doomed", "partial stage")
                finally:
                    self.db.cur = real_cur
                self.assertFalse(self.db.conn.in_transaction)
                self.assertEqual(counts(self.bbpath), before)
                bb.insertText(self.db, "recovery", "partial stage")
                self.assertEqual(
                    serebo.auditIntegrity(self.bbpath)["status"], "PASS")

    # BB-04-C01-01: transaction completion failures
    def test_commit_failure_rolls_back(self):
        before = counts(self.bbpath)
        real_conn = self.db.conn

        class ConnProxy:
            def __getattr__(self, name):
                return getattr(real_conn, name)

            def commit(self):
                raise RuntimeError("simulated commit failure")

        self.db.conn = ConnProxy()
        try:
            with self.assertRaises(RuntimeError):
                self.db.insertData("doomed", "commit failure")
        finally:
            self.db.conn = real_conn
        self.assertFalse(real_conn.in_transaction)
        self.assertEqual(counts(self.bbpath), before)
        bb.insertText(self.db, "recovery", "commit failure")
        self.assertEqual(serebo.auditIntegrity(self.bbpath)["status"],
                         "PASS")

    def test_savepoint_release_failure_rolls_back_recording_only(self):
        self.db.cur.execute("begin immediate")
        self.db.cur.execute(
            "insert into systemdata (dtstamp, key, value) "
            "values ('t', 'caller', 'kept')")
        before = counts(self.bbpath)
        real_cur = self.db.cur
        state = {"failed": False}

        class CursorProxy:
            def __getattr__(self, name):
                return getattr(real_cur, name)

            def execute(self, sql, *args):
                if sql.startswith("release savepoint") \
                        and not state["failed"]:
                    state["failed"] = True
                    raise RuntimeError("simulated release failure")
                return real_cur.execute(sql, *args)

        self.db.cur = CursorProxy()
        try:
            with self.assertRaises(RuntimeError):
                self.db.insertData("doomed", "release failure")
        finally:
            self.db.cur = real_cur
        # Caller transaction still active, recording rolled back.
        self.assertTrue(self.db.conn.in_transaction)
        self.assertEqual(counts(self.bbpath), before)
        bb.insertText(self.db, "inside caller txn", "release recovery")
        self.db.conn.commit()
        conn = sqlite3.connect(self.bbpath)
        self.assertEqual(conn.execute(
            "select value from systemdata where key='caller'"
        ).fetchone()[0], "kept")
        conn.close()
        self.assertEqual(serebo.auditIntegrity(self.bbpath)["status"],
                         "PASS")


if __name__ == "__main__":
    unittest.main()
