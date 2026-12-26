"""SEREBO-BB-02: versioned hash construction tests.

Temporary databases only. Run: python -m unittest discover -s tests -v
"""
import hashlib
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import serebo
import serebo_blackbox as bb
from serebo_blackbox.sereboDB import SereboDB


def legacy_hash(data_bytes):
    """Original v1 composite hash, reproduced for fixture construction."""
    db = object.__new__(SereboDB)
    return SereboDB.hash(db, data_bytes)


def make_v1_box(path, records=2):
    """Create a pre-BB-02 Black Box: no hash_version columns, v1 hashes."""
    conn = sqlite3.connect(path)
    conn.executescript("""
        create table metadata (key text primary key, value text not null);
        create table datalog (ID integer primary key autoincrement,
            dtstamp text not null, hash text not null, data blob,
            description blob not null);
        create unique index datalog_unique on datalog (dtstamp, hash);
        create table blockchain (c_ID integer primary key autoincrement,
            c_dtstamp text not null, c_randomstring text not null,
            c_hash text not null, p_ID integer not null,
            p_dtstamp text not null, p_randomstring text not null,
            p_hash text not null, data text not null);
    """)
    parent = (0, "0", "GenesisBlock:SEREBO_MauriceHTLing", "TheWord:OmAhHum")
    for i in range(1, records + 1):
        dtstamp = "2020:1:%d:0:0:0:0" % i
        data, description = "legacy %d" % i, "desc %d" % i
        dhash = legacy_hash(bytes(dtstamp, "utf-8") + bytes(data, "utf-8")
                            + bytes(description, "utf-8"))
        conn.execute("insert into datalog (dtstamp, hash, data, description)"
                     " values (?,?,?,?)", (dtstamp, dhash, data, description))
        rstring = "R" * 31 + str(i)
        block_input = "".join([parent[1], parent[2], parent[3], dhash])
        chash = legacy_hash(bytes(block_input, "utf-8"))
        conn.execute("insert into blockchain (c_dtstamp, c_randomstring,"
                     " c_hash, p_ID, p_dtstamp, p_randomstring, p_hash, data)"
                     " values (?,?,?,?,?,?,?,?)",
                     (dtstamp, rstring, chash, parent[0], parent[1],
                      parent[2], parent[3], dhash))
        parent = (i, dtstamp, rstring, chash)
    conn.commit()
    conn.close()


class HashV2Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bbpath = os.path.join(self.tmp.name, "blackbox.sdb")

    def make_v2_box(self, records=3):
        db = bb.connectDB(self.bbpath)
        for i in range(records):
            bb.insertText(db, "record %d" % i, "test %d" % i)
        db.conn.close()

    def tamper(self, sql, params=()):
        conn = sqlite3.connect(self.bbpath)
        conn.execute(sql, params)
        conn.commit()
        conn.close()

    # 1-2: determinism, domain separation, field boundaries
    def test_v2_deterministic_and_domain_separated(self):
        a = SereboDB.datalog_digests_v2("t", "data", "desc")
        self.assertEqual(a, SereboDB.datalog_digests_v2("t", "data", "desc"))
        self.assertEqual(list(a), list(SereboDB.V2_ALGORITHMS))
        self.assertEqual(len(a), 12)
        block = SereboDB.block_digests_v2("t", "data", "desc", "x", "y",
                                          "z", "w")
        self.assertNotEqual(a, block)
        representation = SereboDB.representation_v2(a)
        self.assertTrue(representation.startswith("v2:md5="))
        self.assertIn(";sha256=" + a["sha256"] + ";", representation)

    def test_v2_field_boundary_ambiguity(self):
        # Same concatenation, different field splits -> different hashes.
        self.assertNotEqual(SereboDB.datalog_digests_v2("t", "ab", "c"),
                            SereboDB.datalog_digests_v2("t", "a", "bc"))
        self.assertNotEqual(SereboDB.datalog_digests_v2("ta", "b", "c"),
                            SereboDB.datalog_digests_v2("t", "ab", "c"))

    def test_v2_null_field_rejected(self):
        with self.assertRaises(ValueError):
            SereboDB.datalog_digests_v2("t", None, "desc")

    # 3: each datalog field modification detected
    def test_v2_datalog_field_modifications(self):
        for column in ("dtstamp", "data", "description"):
            with self.subTest(column=column):
                self.make_v2_box(2)
                self.tamper("update datalog set %s='forged' where ID=1"
                            % column)
                result = serebo.auditDatahash(self.bbpath)
                self.assertEqual(result["status"], "FAIL")
                os.remove(self.bbpath)

    # 4-6: block determinism, each field, genesis
    def test_v2_block_field_modifications(self):
        for column in ("c_dtstamp", "c_randomstring", "p_ID", "p_dtstamp",
                       "p_randomstring", "p_hash", "data"):
            with self.subTest(column=column):
                self.make_v2_box(2)
                value = "99" if column == "p_ID" else "'forged'"
                self.tamper("update blockchain set %s=%s where c_ID=2"
                            % (column, value))
                result = serebo.auditBlockchainHash(self.bbpath)
                self.assertEqual(result["status"], "FAIL", column)
                os.remove(self.bbpath)

    def test_v2_genesis_block_verified(self):
        self.make_v2_box(1)
        self.assertEqual(serebo.auditIntegrity(self.bbpath)["status"], "PASS")
        self.tamper("update blockchain set c_randomstring='forged' "
                    "where c_ID=1")
        self.assertEqual(serebo.auditBlockchainHash(self.bbpath)["status"],
                         "FAIL")

    def test_new_records_are_version_2(self):
        self.make_v2_box(2)
        conn = sqlite3.connect(self.bbpath)
        self.assertEqual([r[0] for r in conn.execute(
            "select hash_version from datalog")], [2, 2])
        self.assertEqual([r[0] for r in conn.execute(
            "select hash_version from blockchain")], [2, 2])
        self.assertTrue(all(r[0].startswith("v2:md5=") for r in
                            conn.execute("select hash from datalog")))
        # All 12 labelled digests persisted separately for each record.
        for owner in ("datalog", "blockchain"):
            rows = conn.execute(
                "select owner_id, algorithm from hash_digests "
                "where owner_table=?", (owner,)).fetchall()
            self.assertEqual(len(rows), 24)
            self.assertEqual({r[1] for r in rows},
                             set(SereboDB.V2_ALGORITHMS))
        conn.close()
        result = serebo.auditIntegrity(self.bbpath)
        self.assertEqual(result["status"], "PASS")
        self.assertIn("2", result["hash_versions"])

    # 8-10: v1 compatibility and mixed versions
    def test_v1_box_audits_without_modification(self):
        make_v1_box(self.bbpath, 2)
        with open(self.bbpath, "rb") as handle:
            before = hashlib.sha256(handle.read()).hexdigest()
        result = serebo.auditIntegrity(self.bbpath)
        self.assertEqual(result["status"], "PASS")
        self.assertIn("1", result["hash_versions"])
        with open(self.bbpath, "rb") as handle:
            self.assertEqual(hashlib.sha256(handle.read()).hexdigest(),
                             before)

    def test_mixed_v1_v2_box(self):
        make_v1_box(self.bbpath, 2)
        db = bb.connectDB(self.bbpath)  # additive migration on open
        bb.insertText(db, "new v2 record", "after migration")
        db.conn.close()
        conn = sqlite3.connect(self.bbpath)
        self.assertEqual([r[0] for r in conn.execute(
            "select hash_version from datalog order by ID")], [1, 1, 2])
        self.assertEqual([r[0] for r in conn.execute(
            "select hash_version from blockchain order by c_ID")], [1, 1, 2])
        conn.close()
        result = serebo.auditIntegrity(self.bbpath)
        self.assertEqual(result["status"], "PASS")
        self.assertIn("1", result["hash_versions"])
        self.assertIn("2", result["hash_versions"])

    def test_v1_tamper_still_detected_in_mixed_box(self):
        make_v1_box(self.bbpath, 1)
        db = bb.connectDB(self.bbpath)
        bb.insertText(db, "v2", "v2")
        db.conn.close()
        self.tamper("update datalog set data='forged' where ID=1")
        self.assertEqual(serebo.auditDatahash(self.bbpath)["status"], "FAIL")

    # 11: unsupported / malformed versions
    def test_unsupported_hash_version_fails(self):
        self.make_v2_box(1)
        self.tamper("update datalog set hash_version=99 where ID=1")
        result = serebo.auditDatahash(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("unsupported hash version" in f["reason"]
                            for f in result["failures"]))
        self.assertEqual(serebo.auditIntegrity(self.bbpath)["status"],
                         "FAIL")

    def test_malformed_hash_version_fails(self):
        self.make_v2_box(1)
        self.tamper("update blockchain set hash_version='two' where c_ID=1")
        self.assertEqual(serebo.auditBlockchainHash(self.bbpath)["status"],
                         "FAIL")
        self.assertEqual(serebo.auditBlockchainFlow(self.bbpath)["status"],
                         "FAIL")

    # BB-02R: every algorithm verified; 11 valid + 1 invalid must FAIL
    def test_each_digest_tamper_missing_malformed(self):
        for algorithm in SereboDB.V2_ALGORITHMS:
            for action in ("tamper", "missing", "malformed"):
                with self.subTest(algorithm=algorithm, action=action):
                    self.make_v2_box(1)
                    if action == "tamper":
                        self.tamper(
                            "update hash_digests set digest=? where "
                            "owner_table='datalog' and algorithm=?",
                            ("0" * 32 if algorithm == "md5" else
                             self._wrong_digest(algorithm), algorithm))
                    elif action == "missing":
                        self.tamper(
                            "delete from hash_digests where "
                            "owner_table='datalog' and algorithm=?",
                            (algorithm,))
                    else:
                        self.tamper(
                            "update hash_digests set digest='not-hex!' "
                            "where owner_table='datalog' and algorithm=?",
                            (algorithm,))
                    result = serebo.auditDatahash(self.bbpath)
                    self.assertEqual(result["status"], "FAIL")
                    self.assertTrue(any(
                        f.get("algorithm") == algorithm
                        for f in result["failures"]), result["failures"])
                    os.remove(self.bbpath)

    def _wrong_digest(self, algorithm):
        conn = sqlite3.connect(self.bbpath)
        stored = conn.execute(
            "select digest from hash_digests where owner_table='datalog' "
            "and algorithm=?", (algorithm,)).fetchone()[0]
        conn.close()
        return ("0" if stored[0] != "0" else "1") + stored[1:]

    def test_block_digest_tamper_detected(self):
        self.make_v2_box(1)
        self.tamper("update hash_digests set digest=? where "
                    "owner_table='blockchain' and algorithm='blake2s'",
                    ("f" * 64,))
        result = serebo.auditBlockchainHash(self.bbpath)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any(f.get("algorithm") == "blake2s"
                            for f in result["failures"]))

    def test_representation_mismatch_detected(self):
        self.make_v2_box(1)
        self.tamper("update datalog set hash='v2:md5=deadbeef' where ID=1")
        self.assertEqual(serebo.auditDatahash(self.bbpath)["status"], "FAIL")


if __name__ == "__main__":
    unittest.main()
