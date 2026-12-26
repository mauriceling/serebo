"""SEREBO-BB-01: integrity audit reliability tests.

Uses only temporary databases. Run with:
    python -m unittest discover -s tests -v
"""
import hashlib
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import serebo
import serebo_blackbox as bb


def file_digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


class AuditIntegrityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bbpath = os.path.join(self.tmp.name, "blackbox.sdb")

    def make_box(self, records=3):
        db = bb.connectDB(self.bbpath)
        for i in range(records):
            bb.insertText(db, "record %d" % i, "test %d" % i)
        db.conn.close()
        return self.bbpath

    def tamper(self, sql, params=()):
        conn = sqlite3.connect(self.bbpath)
        conn.execute(sql, params)
        conn.commit()
        conn.close()

    def statuses(self, result):
        return {c["check"]: c["status"] for c in result["checks"]}

    # -- valid / empty / single-block -------------------------------------
    def test_valid_box_passes_all(self):
        self.make_box(3)
        result = serebo.auditIntegrity(self.bbpath)
        self.assertEqual(result["status"], "PASS")
        self.assertTrue(all(s == "PASS" for s in self.statuses(result).values()))
        self.assertEqual(result["failures"], [])

    def test_empty_database(self):
        db = bb.connectDB(self.bbpath)
        db.conn.close()
        result = serebo.auditIntegrity(self.bbpath)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(serebo.auditBlockchainFlow(self.bbpath)["checked"], 0)

    def test_single_block(self):
        self.make_box(1)
        result = serebo.auditIntegrity(self.bbpath)
        self.assertEqual(result["status"], "PASS")

    def test_missing_genesis_block_id_detected(self):
        # Chain beginning at block ID 2 whose first block otherwise carries
        # valid genesis parent information must still FAIL (BB-01-C01).
        self.make_box(2)
        self.tamper("delete from blockchain where c_ID=1")
        self.tamper("delete from datalog where ID=1")
        self.tamper("update blockchain set p_ID=0, p_dtstamp='0', "
                    "p_randomstring='GenesisBlock:SEREBO_MauriceHTLing', "
                    "p_hash='TheWord:OmAhHum' where c_ID=2")
        before = file_digest(self.bbpath)
        result = serebo.auditBlockchainFlow(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any(f["record_id"] == 2
                            and "missing genesis block" in f["reason"]
                            and "first block ID is 2" in f["reason"]
                            for f in result["failures"]))
        self.assertEqual(file_digest(self.bbpath), before)

    def test_genesis_parent_tamper_detected(self):
        self.make_box(1)
        self.tamper("update blockchain set p_hash='forged' where c_ID=1")
        result = serebo.auditBlockchainFlow(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("genesis" in f["reason"]
                            for f in result["failures"]))

    # -- datalog tampering --------------------------------------------------
    def test_modified_datalog_record(self):
        self.make_box(3)
        self.tamper("update datalog set data='forged' where ID=2")
        result = serebo.auditDatahash(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        # BB-02R: one failure per algorithm for the tampered record.
        self.assertEqual({f["record_id"] for f in result["failures"]}, {2})
        self.assertEqual(len(result["failures"]), 12)

    def test_modified_datalog_hash(self):
        self.make_box(3)
        self.tamper("update datalog set hash='00:11' where ID=2")
        self.assertEqual(serebo.auditDatahash(self.bbpath)["status"], "FAIL")
        result = serebo.auditDataBlockchain(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("hash mismatch" in f["reason"]
                            for f in result["failures"]))

    def test_missing_datalog_record(self):
        self.make_box(3)
        self.tamper("delete from datalog where ID=2")
        result = serebo.auditDataBlockchain(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any(f["record_id"] == 2 for f in result["failures"]))
        self.assertEqual(serebo.auditCount(self.bbpath)["status"], "FAIL")

    def test_missing_blockchain_record(self):
        self.make_box(3)
        self.tamper("delete from blockchain where c_ID=2")
        result = serebo.auditIntegrity(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(self.statuses(result)["audit_data_blockchain"], "FAIL")
        self.assertEqual(self.statuses(result)["audit_blockchainflow"], "FAIL")

    def test_timestamp_mismatch(self):
        self.make_box(3)
        self.tamper("update blockchain set c_dtstamp='1999:1:1:0:0:0:0' "
                    "where c_ID=2")
        result = serebo.auditCount(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("timestamp mismatch" in f["reason"]
                            for f in result["failures"]))

    def test_blockchain_data_mismatch(self):
        self.make_box(3)
        self.tamper("update blockchain set data='00:11' where c_ID=2")
        result = serebo.auditDataBlockchain(self.bbpath)
        self.assertEqual(result["status"], "FAIL")

    # -- blockchain tampering ----------------------------------------------
    def test_modified_block_hash(self):
        self.make_box(3)
        self.tamper("update blockchain set c_hash='00:11' where c_ID=2")
        result = serebo.auditBlockchainHash(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        # BB-02R: representation tamper is one failure; digests intact.
        self.assertEqual({f["record_id"] for f in result["failures"]}, {2})
        self.assertEqual(len(result["failures"]), 1)

    def test_modified_parent_reference(self):
        self.make_box(3)
        self.tamper("update blockchain set p_hash='forged' where c_ID=3")
        result = serebo.auditBlockchainFlow(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any(f["record_id"] == 3 for f in result["failures"]))

    def test_final_block_verified(self):
        # Tamper only with the final block's parent link: flow audit must
        # not omit the last block.
        self.make_box(2)
        self.tamper("update blockchain set p_randomstring='forged' "
                    "where c_ID=2")
        self.assertEqual(serebo.auditBlockchainFlow(self.bbpath)["status"],
                         "FAIL")

    def test_id_gap_detected(self):
        self.make_box(4)
        self.tamper("delete from blockchain where c_ID=2")
        self.tamper("delete from datalog where ID=2")
        result = serebo.auditBlockchainFlow(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("missing block ID" in f["reason"]
                            for f in result["failures"]))

    def test_duplicate_parent_reference(self):
        self.make_box(3)
        self.tamper("update blockchain set p_ID=1 where c_ID=3")
        result = serebo.auditBlockchainFlow(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("duplicate parent" in f["reason"]
                            for f in result["failures"]))

    # -- invalid paths / read-only ------------------------------------------
    def test_nonexistent_path_errors_and_creates_nothing(self):
        missing = os.path.join(self.tmp.name, "nope.sdb")
        result = serebo.auditIntegrity(missing)
        self.assertEqual(result["status"], "ERROR")
        self.assertFalse(os.path.exists(missing))

    def test_non_blackbox_file_errors(self):
        path = os.path.join(self.tmp.name, "other.sdb")
        conn = sqlite3.connect(path)
        conn.execute("create table t (x text)")
        conn.commit()
        conn.close()
        result = serebo.auditIntegrity(path)
        self.assertEqual(result["status"], "ERROR")

    def test_audits_leave_database_unchanged(self):
        self.make_box(3)
        before = file_digest(self.bbpath)
        listing_before = sorted(os.listdir(self.tmp.name))
        serebo.auditIntegrity(self.bbpath)
        serebo.auditCount(self.bbpath)
        serebo.auditDatahash(self.bbpath)
        serebo.auditDataBlockchain(self.bbpath)
        serebo.auditBlockchainHash(self.bbpath)
        serebo.auditBlockchainFlow(self.bbpath)
        self.assertEqual(file_digest(self.bbpath), before)
        self.assertEqual(sorted(os.listdir(self.tmp.name)), listing_before)

    def test_failed_check_never_overall_pass(self):
        self.make_box(3)
        self.tamper("update datalog set data='forged' where ID=1")
        result = serebo.auditIntegrity(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertNotEqual(result["status"], "PASS")

    # -- CLI ------------------------------------------------------------------
    def run_cli(self, *args):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return subprocess.run(
            [sys.executable, os.path.join(root, "serebo.py")] + list(args),
            capture_output=True, text=True, cwd=root)

    def test_cli_audit_integrity_exit_codes(self):
        self.make_box(2)
        ok = self.run_cli("audit_integrity", "--bbpath=" + self.bbpath)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn("audit_integrity: PASS", ok.stdout)
        self.tamper("update datalog set data='forged' where ID=1")
        bad = self.run_cli("audit_integrity", "--bbpath=" + self.bbpath)
        self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
        self.assertIn("audit_integrity: FAIL", bad.stdout)

    def test_cli_missing_path_exit_code_and_no_creation(self):
        missing = os.path.join(self.tmp.name, "missing.sdb")
        proc = self.run_cli("audit_integrity", "--bbpath=" + missing)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("ERROR", proc.stdout)
        self.assertFalse(os.path.exists(missing))


if __name__ == "__main__":
    unittest.main()
