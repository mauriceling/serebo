"""!
Secured Recorder Box (SEREBO) Command Line Interface (CLI)

Date created: 17th May 2018

License: GNU General Public License version 3 for academic or 
not-for-profit use only


SEREBO is free software: you can redistribute it and/or modify it 
under the messages of the GNU General Public License as published by the 
Free Software Foundation, either version 3 of the License, or (at your 
option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program. If not, see <http://www.gnu.org/licenses/>.
"""
import argparse
import random
import os
import sqlite3
import sys

import serebo_blackbox as bb
import serebo_notary_api as notary


def initialize(bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to initialize SEREBO blackbox.

    Usage:

        python serebo.py init --bbpath=<path to SEREBO black box>

    For example:

        python serebo.py init --bbpath="serebo_blackbox\\blackbox.sdb"

    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    try:
        sqlstmt = """insert into metadata (key, value) values ("serebo_blackbox_path", "%s");""" % (str(db.path))
        db.cur.execute(sqlstmt)
        db.conn.commit()
    except sqlite3.IntegrityError: pass
    print("")
    rdat = {"SEREBO Black Box": db,
            "Black Box Path": str(db.path)}
    return rdat

def insertText(message, description="NA", 
               bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to insert a text string into SEREBO blackbox.

    Usage:

        python serebo.py intext --message=<text message to be inserted> --description=<explanatory description for this insertion> --bbpath=<path to SEREBO black box>

    For example:

        python serebo.py intext --message="This is a text message for insertion" --description="Texting 1" --bbpath="serebo_blackbox\\blackbox.sdb"

    @param message String: Text string to be inserted.
    @param description String: Explanation string for this entry event. Default = NA.
    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    rdata = bb.insertText(db, message, description)
    print("")
    print("Insert Text Status ...")
    rdat = {"SEREBO Black Box": db,
            "Black Box Path": str(db.path),
            "Date Time Stamp": str(rdata["DateTimeStamp"]),
            "Message": str(rdata["Data"]),
            "Description": str(rdata["UserDescription"]),
            "Data Hash": str(rdata["DataHash"])}
    return rdat

def logFile(filepath, description="NA",
            bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to log a file into SEREBO blackbox.

    Usage:

        python serebo.py logfile --filepath=<path of file to log> --description=<explanatory description for this insertion> --bbpath=<path to SEREBO black box>

    For example:

        python serebo.py logfile --filepath=doxygen_serebo  --description="Doxygen file for SEREBO" --bbpath="serebo_blackbox\\blackbox.sdb"

    @param fileapth String: Path of file to log in SEREBO black box.
    @param description String: Explanation string for this entry event. Default = NA.
    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    rdata = bb.logFile(db, filepath, description)
    print("")
    print("File Logging Status ...")
    rdat = {"SEREBO Black Box": db,
            "Black Box Path": str(db.path),
            "Date Time Stamp": str(rdata["DateTimeStamp"]),
            "File Hash": str(rdata["Data"]),
            "Description": str(rdata["UserDescription"]),
            "Data Hash": str(rdata["DataHash"])}
    return rdat

def systemData():
    
    """!
    Function to print out data and test hashes of current platform - This does not insert a record into SEREBO Black Box.

    Usage:

        python serebo.py sysdata
    """
    data = bb.systemData()
    print("")
    print("System Data ...")
    rdat = {"architecture": str(data["architecture"]),
            "machine": str(data["machine"]),
            "node": str(data["node"]),
            "platform": str(data["platform"]),
            "processor": str(data["processor"]),
            "python_build": str(data["python_build"]),
            "python_compiler": str(data["python_compiler"]),
            "python_implementation": str(data["python_implementation"]),
            "python_branch": str(data["python_branch"]),
            "python_revision": str(data["python_revision"]),
            "python_version": str(data["python_version"]),
            "release": str(data["release"]),
            "system": str(data["system"]),
            "version": str(data["version"]),
            "hashdata": str(data["hashdata"]),
            "hash_md5": str(data["hash_md5"]),
            "hash_sha1": str(data["hash_sha1"]),
            "hash_sha224": str(data["hash_sha224"]),
            "hash_sha3_224": str(data["hash_sha3_224"]),
            "hash_sha256": str(data["hash_sha256"]),
            "hash_sha3_256": str(data["hash_sha3_256"]),
            "hash_sha384": str(data["hash_sha384"]),
            "hash_sha3_384": str(data["hash_sha3_384"]),
            "hash_sha512": str(data["hash_sha512"]),
            "hash_sha3_512": str(data["hash_sha3_512"]),
            "hash_blake2b": str(data["hash_blake2b"]),
            "hash_blake2s": str(data["hash_blake2s"])}
    return rdat

def systemRecord(bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to record data and test hashes of current platform.

    Usage:

        python serebo.py sysrecord --bbpath=<path to SEREBO black box>

    For example:

        python serebo.py sysrecord --bbpath="serebo_blackbox\\blackbox.sdb"

    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    data = bb.systemData()
    dtstamp = bb.dateTime(db)
    sqlstmt = """insert into systemdata (dtstamp, key, value) values 
        ("%s", "%s", "%s");"""
    print("")
    print("System Data ...")
    for k in data:
        if k != "hashdata":
            db.cur.execute(sqlstmt % (str(dtstamp), str(k), 
                                      str(data[k])))
    db.conn.commit()
    rdat = {"SEREBO Black Box": db,
            "Black Box Path": str(db.path),
            "architecture": str(data["architecture"]),
            "machine": str(data["machine"]),
            "node": str(data["node"]),
            "platform": str(data["platform"]),
            "processor": str(data["processor"]),
            "python_build": str(data["python_build"]),
            "python_compiler": str(data["python_compiler"]),
            "python_implementation": str(data["python_implementation"]),
            "python_branch": str(data["python_branch"]),
            "python_revision": str(data["python_revision"]),
            "python_version": str(data["python_version"]),
            "release": str(data["release"]),
            "system": str(data["system"]),
            "version": str(data["version"]),
            "hashdata": str(data["hashdata"]),
            "hash_md5": str(data["hash_md5"]),
            "hash_sha1": str(data["hash_sha1"]),
            "hash_sha224": str(data["hash_sha224"]),
            "hash_sha3_224": str(data["hash_sha3_224"]),
            "hash_sha256": str(data["hash_sha256"]),
            "hash_sha3_256": str(data["hash_sha3_256"]),
            "hash_sha384": str(data["hash_sha384"]),
            "hash_sha3_384": str(data["hash_sha3_384"]),
            "hash_sha512": str(data["hash_sha512"]),
            "hash_sha3_512": str(data["hash_sha3_512"]),
            "hash_blake2b": str(data["hash_blake2b"]),
            "hash_blake2s": str(data["hash_blake2s"])}
    return rdat

def fileHash(filepath):
    """!
    Function to generate and print out hash of a file.

    Usage:

        python serebo.py fhash --filepath=<path of file to hash>

    For example:

        python serebo.py fhash --filepath=doxygen_serebo

    @param fileapth String: Path of file to process.
    """
    fHash = bb.fileHash(filepath)
    print("")
    rdat = {"File Path": str(filepath),
            "File Hash": str(fHash)}
    return rdat

def localCode(length, description=None, 
              bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to generate a random string, and log this generation into SEREBO Black Box.

    Usage:

        python serebo.py localcode --length=<length of random string> --description=<explanatory description for this insertion> --bbpath=<path to SEREBO black box> 

    For example:

        python serebo.py localcode --length=10 --description="Notarizing certificate ABC123" --bbpath="serebo_blackbox\\blackbox.sdb"

    @param length Integer: Length of random string to generate
    @param description String: Explanation string for this entry event. Default = None.
    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    rstring = bb.randomString(db, length)
    description = ["Local random string generation"] + [description]
    description = " | ".join(description)
    rdata = bb.insertFText(db, rstring, description)
    print("")
    print("Generate Random String (Local) ...")
    rdat = {"SEREBO Black Box": db,
            "Black Box Path": str(db.path),
            "Date Time Stamp": str(rdata["DateTimeStamp"]),
            "Random String": str(rstring)}
    return rdat

def localDTS(bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to get date time string. This event is not logged.

    Usage:

        python serebo.py localdts --bbpath=<path to SEREBO black box> 

    For example:

        python serebo.py localdts --bbpath="serebo_blackbox\\blackbox.sdb"

    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    dts = bb.dateTime(db)
    print("")
    rdat = {"SEREBO Black Box": db,
            "Black Box Path": str(db.path),
            "Date Time Stamp": str(dts)}
    return rdat

def stringHash(message, bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to generate hash for a data string. This event is not logged.

    Usage:

        python serebo.py shash --message=<string to hash> --bbpath=<path to SEREBO black box> 

    For example:

        python serebo.py shash --message="SEREBO is hosted at https://github.com/mauriceling/serebo" --bbpath="serebo_blackbox\\blackbox.sdb"

    @param message String: Message to generate hash.
    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    x = bb.stringHash(db, message)
    print("")
    rdat = {"SEREBO Black Box": db,
            "Black Box Path": str(db.path),
            "Data String": str(message),
            "Data Hash": str(x)}
    return rdat

def selfSign(bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to self-sign (self-notarization) SEREBO Black Box.

    Usage:

        python serebo.py selfsign --bbpath=<path to SEREBO black box> 

    For example:

        python serebo.py selfsign --bbpath="serebo_blackbox\\blackbox.sdb"

    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    rstring = bb.randomString(db, 32) 
    rdata = bb.insertFText(db, rstring, "Self notarization")
    print("")
    print("Self-Signing / Self-Notarization ...")
    rdat = {"SEREBO Black Box": db,
            "Black Box Path": str(db.path),
            "Date Time Stamp": str(rdata["DateTimeStamp"]),
            "Random String": str(rstring)}
    return rdat

def viewSelfNotarizations(bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to view all self notarizations for this SEREBO Black Box - This does not insert a record into SEREBO Black Box.

    Usage:

        python serebo.py viewselfnote --bbpath=<path to SEREBO black box> 

    For example:

        python serebo.py viewselfnote --bbpath="serebo_blackbox\\blackbox.sdb"

    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    print("")
    print("Black Box Path: %s" % str(bbpath))
    sqlstmt = """select dtstamp, data from datalog where description like 'Self notarization'"""
    print("")
    print("Self Notarization(s) ...")
    rdat = []
    for row in db.cur.execute(sqlstmt):
        tempD = {"Date Time Stamp": str(row[0]),
                 "Hash": str(row[1])}
        rdat.append(tempD)
    return rdat

def searchMessage(message, mode="like",
                  bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to search SEREBO Black Box for a message - This does not insert a record into SEREBO Black Box.

    Usage: 

        python serebo.py searchmsg --mode=<search mode> --message=<search message> --bbpath=<path to SEREBO black box>

    For example:

        python serebo.py searchmsg --mode="like" --message="Self%" --bbpath="serebo_blackbox\\blackbox.sdb"

    @param message String: Case sensitive search message.
    @param mode String: Mode of search. Allowable modes are "like" and "exact". If mode is "like", wildcards such as "_" (matches any single character) and "%" (matches any number of characters). Default = "like".
    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    mode = str(mode)
    message = str(message)
    result = bb.searchDatalog(db, message, "data", mode)
    rdat = []
    for row in result:
        tempD = {"Date Time Stamp": str(row[1]),
                 "Message": str(row[3]),
                 "Description": str(row[4])}
        rdat.append(tempD)
    return rdat

def searchDescription(message, mode="like",
                      bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to search SEREBO Black Box for a description - This does not insert a record into SEREBO Black Box.

    Usage: 

        python serebo.py searchdesc --mode=<search mode> --message=<search term> --bbpath=<path to SEREBO black box>

    For example:

        python serebo.py searchdesc --mode="like" --message="%NA%" --bbpath="serebo_blackbox\\blackbox.sdb"

    @param message String: Case sensitive search term.
    @param mode String: Mode of search. Allowable modes are "like" and "exact". If mode is "like", wildcards such as "_" (matches any single character) and "%" (matches any number of characters). Default = "like".
    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    mode = str(mode)
    message = str(message)
    result = bb.searchDatalog(db, message, "description", mode)
    rdat = []
    for row in result:
        tempD = {"Date Time Stamp": str(row[1]),
                 "Message": str(row[3]),
                 "Description": str(row[4])}
        rdat.append(tempD)
    return rdat

def searchFile(filepath, bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to search SEREBO Black Box for a file logging event - This does not insert a record into SEREBO Black Box.

    Usage: 

        python serebo.py searchfile --filepath=<path to file for searching> --bbpath=<path to SEREBO black box>

    For example:

        python serebo.py searchfile --filepath=doxygen_serebo --bbpath="serebo_blackbox\\blackbox.sdb"

    @param fileapth String: Path of file to search in SEREBO black box.
    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    filepath = str(filepath)
    absPath = bb.absolutePath(filepath)
    fHash = bb.fileHash(absPath)
    result = bb.searchDatalog(db, fHash, "data", "exact")
    rdat = []
    for row in result:
        tempD = {"File Path": filepath,
                 "Absolute File Path": absPath,
                 "Date Time Stamp": str(row[1]),
                 "Message": str(row[3]),
                 "Description": str(row[4])}
        rdat.append(tempD)
    return rdat

# ---------------------------------------------------------------------------
# Integrity auditing (SEREBO-BB-01)
#
# Every audit opens the Black Box read-only, never creates or modifies a
# database, and returns a structured result:
#
#   {"check": <name>, "status": "PASS"|"FAIL"|"ERROR",
#    "checked": <int>, "failures": [{"record_id": ..., "reason": ...}, ...],
#    "message": <summary>}
#
# PASS  - the check ran to completion and found no inconsistency.
# FAIL  - the check ran and found one or more inconsistencies (see failures).
# ERROR - the check could not be performed (missing/invalid database,
#         missing tables, unreadable records at the database level).
#
# Hash versions (SEREBO-BB-02): version 1 is the original construction,
# verified exactly as before; version 2 is SHA-256 over length-prefixed,
# domain-separated fields, all 12 v1 algorithms (BB-02R; see
# SereboDB.digests_v2). The stored
# hash_version column selects verification; databases predating the
# column are read as version 1 without modification. A PASS over
# version 1 records does not imply version 2 guarantees for them.
# ---------------------------------------------------------------------------

_GENESIS_PARENT = {"p_ID": 0,
                   "p_dtstamp": "0",
                   "p_randomstring": "GenesisBlock:SEREBO_MauriceHTLing",
                   "p_hash": "TheWord:OmAhHum"}


def _audit_result(check, status, checked, failures, message,
                  hash_versions=None):
    return {"check": check, "status": status, "checked": checked,
            "failures": failures, "message": message,
            "hash_versions": hash_versions or {}}


def _version_expr(db, table):
    """SQL expression for a table's hash_version (1 if column absent)."""
    columns = [row[1] for row in
               db.cur.execute("pragma table_info(%s)" % table)]
    return "hash_version" if "hash_version" in columns else "1"


def _count_versions(versions):
    counts = {}
    for version in versions:
        key = str(version)
        counts[key] = counts.get(key, 0) + 1
    return counts


def _open_audit_db(check, bbpath):
    """Open a Black Box read-only for auditing.

    Returns (db, None) on success or (None, error_result) when the path is
    missing/invalid or the required tables are absent. Never creates a
    database or modifies an existing one.
    """
    try:
        db = bb.connectDB(bbpath, read_only=True)
    except (FileNotFoundError, sqlite3.Error, OSError) as exc:
        return None, _audit_result(
            check, "ERROR", 0, [],
            "Cannot open Black Box read-only at %s: %s" % (bbpath, exc))
    try:
        tables = {row[0] for row in db.cur.execute(
            "select name from sqlite_master where type='table'")}
    except sqlite3.Error as exc:
        db.conn.close()
        return None, _audit_result(
            check, "ERROR", 0, [],
            "Cannot read Black Box at %s: %s" % (bbpath, exc))
    missing = {"datalog", "blockchain"} - tables
    if missing:
        db.conn.close()
        return None, _audit_result(
            check, "ERROR", 0, [],
            "Not a SEREBO Black Box (missing table(s): %s): %s"
            % (", ".join(sorted(missing)), bbpath))
    return db, None


def _fetch_all(db, check, sqlstmt):
    """Run a read-only query; return (rows, None) or (None, error_result)."""
    try:
        return [row for row in db.cur.execute(sqlstmt)], None
    except sqlite3.Error as exc:
        return None, _audit_result(
            check, "ERROR", 0, [], "Database read failed: %s" % exc)


def _print_audit_result(result):
    print("")
    print("%s: %s (checked %s)" % (result["check"], result["status"],
                                   result["checked"]))
    for failure in result["failures"]:
        print("  FAIL record %s: %s" % (failure.get("record_id"),
                                        failure.get("reason")))
    if result.get("hash_versions"):
        print("  hash versions: %s" % ", ".join(
            "v%s x %s" % item
            for item in sorted(result["hash_versions"].items())))
    print("  %s" % result["message"])


def _as_text(value):
    """Return value as text, or None if it cannot be represented as text."""
    if value is None:
        return None
    if isinstance(value, bytes):
        try:
            return value.decode("utf-8")
        except UnicodeDecodeError:
            return None
    return str(value)


def _fetch_digests(db, owner_table):
    """Stored v2 digests: {owner_id: {algorithm: digest}} ({} if absent)."""
    tables = {row[0] for row in db.cur.execute(
        "select name from sqlite_master where type='table'")}
    if "hash_digests" not in tables:
        return {}
    digests = {}
    for owner_id, algorithm, digest in db.cur.execute(
            "select owner_id, algorithm, digest from hash_digests "
            "where owner_table=?", (owner_table,)):
        digests.setdefault(owner_id, {})[algorithm] = digest
    return digests


def _verify_v2_digests(record_id, expected, stored_digests, representation):
    """Verify all 12 v2 digests; return a list of failure dicts.

    Every expected algorithm must be present, correctly formatted
    (lowercase hex of the algorithm's digest size) and equal to the
    independently recomputed digest; the canonical representation must
    match the stored digests. One bad digest fails the record.
    """
    failures = []
    for algorithm, expected_digest in expected.items():
        stored = stored_digests.get(algorithm)
        if stored is None:
            failures.append({"record_id": record_id, "algorithm": algorithm,
                             "reason": "missing %s digest (expected %s)"
                                       % (algorithm, expected_digest)})
        elif not isinstance(stored, str) or len(stored) != len(expected_digest) \
                or any(c not in "0123456789abcdef" for c in stored):
            failures.append({"record_id": record_id, "algorithm": algorithm,
                             "reason": "malformed %s digest: stored %r, "
                                       "expected %s"
                                       % (algorithm, stored, expected_digest)})
        elif stored != expected_digest:
            failures.append({"record_id": record_id, "algorithm": algorithm,
                             "reason": "%s digest mismatch: stored %s, "
                                       "expected %s"
                                       % (algorithm, stored, expected_digest)})
    for algorithm in sorted(set(stored_digests) - set(expected)):
        failures.append({"record_id": record_id, "algorithm": algorithm,
                         "reason": "unsupported digest algorithm: %s"
                                   % algorithm})
    if not failures:
        canonical = "v2:" + ";".join(
            "%s=%s" % (name, stored_digests[name]) for name in expected)
        if representation != canonical:
            failures.append({"record_id": record_id,
                             "reason": "hash representation does not match "
                                       "stored digests: stored %s, "
                                       "expected %s"
                                       % (representation, canonical)})
    return failures

def auditDatahash(bbpath="serebo_blackbox\\blackbox.sdb"):
    """Verify every datalog record hash (read-only, v1 and v2)."""
    check = "audit_datahash"
    db, error = _open_audit_db(check, bbpath)
    if error:
        _print_audit_result(error)
        return error
    rows, error = _fetch_all(
        db, check,
        "select ID, dtstamp, data, description, hash, %s "
        "from datalog order by ID" % _version_expr(db, "datalog"))
    if error:
        db.conn.close()
        _print_audit_result(error)
        return error
    failures = []
    versions = []
    stored_digests = _fetch_digests(db, "datalog")
    for row in rows:
        record_id, dtstamp, data, description, stored, version = row
        versions.append(version)
        fields = [_as_text(v) for v in (dtstamp, data, description, stored)]
        if any(v is None for v in fields):
            failures.append({"record_id": record_id,
                             "reason": "malformed record: null or "
                                       "non-text field"})
            continue
        dtstamp, data, description, stored = fields
        if version == 1:
            computed = db.hash(bytes(dtstamp, "utf-8")
                               + bytes(data, "utf-8")
                               + bytes(description, "utf-8"))
            if computed != stored:
                failures.append({"record_id": record_id,
                                 "reason": "datalog hash mismatch (v1): "
                                           "stored %s, computed %s"
                                           % (stored, computed)})
        elif version == 2:
            expected = db.datalog_digests_v2(dtstamp, data, description)
            failures.extend(_verify_v2_digests(
                record_id, expected, stored_digests.get(record_id, {}),
                stored))
        else:
            failures.append({"record_id": record_id,
                             "reason": "unsupported hash version: %r"
                                       % (version,)})
    db.conn.close()
    status = "FAIL" if failures else "PASS"
    result = _audit_result(
        check, status, len(rows), failures,
        "%d datalog record(s) verified, %d failure(s)"
        % (len(rows), len(failures)),
        hash_versions=_count_versions(versions))
    _print_audit_result(result)
    return result


def _reconcile(check, bbpath, compare_hash):
    """Reconcile datalog against blockchain by record ID (read-only).

    Detects missing/unmatched IDs on either side, timestamp mismatches,
    duplicate parent references, and (when compare_hash) mismatches
    between datalog.hash and blockchain.data. No inner join is used, so
    unmatched records are reported rather than silently excluded.
    """
    db, error = _open_audit_db(check, bbpath)
    if error:
        _print_audit_result(error)
        return error
    datalog_rows, error = _fetch_all(
        db, check,
        "select ID, dtstamp, hash, %s from datalog order by ID"
        % _version_expr(db, "datalog"))
    if error:
        db.conn.close()
        _print_audit_result(error)
        return error
    chain_rows, error = _fetch_all(
        db, check,
        "select c_ID, c_dtstamp, p_ID, data, %s "
        "from blockchain order by c_ID" % _version_expr(db, "blockchain"))
    db.conn.close()
    if error:
        _print_audit_result(error)
        return error

    datalog = {}
    failures = []
    versions = []
    for record_id, dtstamp, dhash, version in datalog_rows:
        versions.append(version)
        if version not in (1, 2):
            failures.append({"record_id": record_id,
                             "reason": "unsupported datalog hash "
                                       "version: %r" % (version,)})
        if record_id in datalog:
            failures.append({"record_id": record_id,
                             "reason": "duplicate datalog ID"})
        datalog[record_id] = (dtstamp, dhash)
    chain = {}
    parent_refs = {}
    for c_id, c_dtstamp, p_id, data, version in chain_rows:
        versions.append(version)
        if version not in (1, 2):
            failures.append({"record_id": c_id,
                             "reason": "unsupported blockchain hash "
                                       "version: %r" % (version,)})
        if c_id in chain:
            failures.append({"record_id": c_id,
                             "reason": "duplicate blockchain ID"})
        chain[c_id] = (c_dtstamp, p_id, data)
        parent_refs.setdefault(p_id, []).append(c_id)

    for record_id in sorted(set(datalog) - set(chain)):
        failures.append({"record_id": record_id,
                         "reason": "datalog record has no corresponding "
                                   "blockchain record"})
    for record_id in sorted(set(chain) - set(datalog)):
        failures.append({"record_id": record_id,
                         "reason": "blockchain record has no corresponding "
                                   "datalog record"})
    for record_id in sorted(set(datalog) & set(chain)):
        d_dtstamp, d_hash = datalog[record_id]
        c_dtstamp, _p_id, c_data = chain[record_id]
        if _as_text(d_dtstamp) != _as_text(c_dtstamp):
            failures.append({"record_id": record_id,
                             "reason": "timestamp mismatch: datalog %s, "
                                       "blockchain %s"
                                       % (d_dtstamp, c_dtstamp)})
        if compare_hash and _as_text(d_hash) != _as_text(c_data):
            failures.append({"record_id": record_id,
                             "reason": "hash mismatch: datalog hash %s, "
                                       "blockchain data %s"
                                       % (d_hash, c_data)})
    for p_id, children in sorted(parent_refs.items(),
                                 key=lambda item: str(item[0])):
        if len(children) > 1:
            failures.append({"record_id": p_id,
                             "reason": "duplicate parent reference: blocks "
                                       "%s all reference parent %s"
                                       % (children, p_id)})

    checked = max(len(datalog), len(chain))
    status = "FAIL" if failures else "PASS"
    result = _audit_result(
        check, status, checked, failures,
        "%d datalog record(s), %d blockchain record(s), %d failure(s)"
        % (len(datalog), len(chain), len(failures)),
        hash_versions=_count_versions(versions))
    _print_audit_result(result)
    return result


def auditCount(bbpath="serebo_blackbox\\blackbox.sdb"):
    """Reconcile datalog/blockchain IDs and timestamps (read-only).

    Equal counts alone are not success: ID sets and per-record timestamps
    must match exactly.
    """
    return _reconcile("audit_count", bbpath, compare_hash=False)


def auditDataBlockchain(bbpath="serebo_blackbox\\blackbox.sdb"):
    """Reconcile datalog/blockchain mapping including hashes (read-only)."""
    return _reconcile("audit_data_blockchain", bbpath, compare_hash=True)


def auditBlockchainHash(bbpath="serebo_blackbox\\blackbox.sdb"):
    """Verify every block hash (read-only, v1 and v2)."""
    check = "audit_blockchainhash"
    db, error = _open_audit_db(check, bbpath)
    if error:
        _print_audit_result(error)
        return error
    rows, error = _fetch_all(
        db, check,
        "select c_ID, c_dtstamp, c_randomstring, p_ID, p_dtstamp, "
        "p_randomstring, p_hash, data, c_hash, %s "
        "from blockchain order by c_ID" % _version_expr(db, "blockchain"))
    if error:
        db.conn.close()
        _print_audit_result(error)
        return error
    failures = []
    versions = []
    stored_digests = _fetch_digests(db, "blockchain")
    for row in rows:
        c_id = row[0]
        version = row[9]
        versions.append(version)
        fields = [_as_text(v) for v in row[1:9]]
        if any(v is None for v in fields):
            failures.append({"record_id": c_id,
                             "reason": "malformed block: null or "
                                       "non-text field"})
            continue
        (c_dtstamp, c_randomstring, p_id, p_dtstamp, p_randomstring,
         p_hash, data, c_hash) = fields
        if version == 1:
            hashdata = "".join([p_dtstamp, p_randomstring, p_hash, data])
            computed = db.hash(bytes(hashdata, "utf-8"))
            if computed != c_hash:
                failures.append({"record_id": c_id,
                                 "reason": "block hash mismatch (v1): "
                                           "stored %s, computed %s"
                                           % (c_hash, computed)})
        elif version == 2:
            expected = db.block_digests_v2(c_dtstamp, c_randomstring, p_id,
                                           p_dtstamp, p_randomstring,
                                           p_hash, data)
            failures.extend(_verify_v2_digests(
                c_id, expected, stored_digests.get(c_id, {}), c_hash))
        else:
            failures.append({"record_id": c_id,
                             "reason": "unsupported hash version: %r"
                                       % (version,)})
    db.conn.close()
    status = "FAIL" if failures else "PASS"
    result = _audit_result(
        check, status, len(rows), failures,
        "%d block(s) verified, %d failure(s)" % (len(rows), len(failures)),
        hash_versions=_count_versions(versions))
    _print_audit_result(result)
    return result


def auditBlockchainFlow(bbpath="serebo_blackbox\\blackbox.sdb"):
    """Verify parent-chain linkage (read-only).

    The first block must carry the expected genesis parent information;
    every subsequent block (including the final block) must reference the
    preceding block's ID, timestamp, random string and hash. ID gaps and
    duplicate parent references are reported. IDs are read in order and
    are not assumed contiguous for linkage purposes.
    """
    check = "audit_blockchainflow"
    db, error = _open_audit_db(check, bbpath)
    if error:
        _print_audit_result(error)
        return error
    rows, error = _fetch_all(
        db, check,
        "select c_ID, c_dtstamp, c_randomstring, c_hash, "
        "p_ID, p_dtstamp, p_randomstring, p_hash, %s "
        "from blockchain order by c_ID" % _version_expr(db, "blockchain"))
    db.conn.close()
    if error:
        _print_audit_result(error)
        return error

    failures = []
    if not rows:
        result = _audit_result(check, "PASS", 0, [],
                               "empty blockchain: no blocks to verify")
        _print_audit_result(result)
        return result

    blocks = []
    for row in rows:
        blocks.append({"c_ID": row[0], "c_dtstamp": _as_text(row[1]),
                       "c_randomstring": _as_text(row[2]),
                       "c_hash": _as_text(row[3]), "p_ID": row[4],
                       "p_dtstamp": _as_text(row[5]),
                       "p_randomstring": _as_text(row[6]),
                       "p_hash": _as_text(row[7]),
                       "hash_version": row[8]})

    for block in blocks:
        if block["hash_version"] not in (1, 2):
            failures.append({"record_id": block["c_ID"],
                             "reason": "unsupported hash version: %r"
                                       % (block["hash_version"],)})

    # ID gaps / duplicates in the block sequence.
    ids = [b["c_ID"] for b in blocks]
    for previous, current in zip(ids, ids[1:]):
        if current == previous:
            failures.append({"record_id": current,
                             "reason": "duplicate block ID"})
        elif isinstance(previous, int) and isinstance(current, int) \
                and current > previous + 1:
            failures.append({"record_id": current,
                             "reason": "missing block ID(s) %s between "
                                       "blocks %s and %s"
                                       % (list(range(previous + 1, current)),
                                          previous, current)})

    # Genesis block ID and parent information.
    first = blocks[0]
    if first["c_ID"] != 1:
        failures.append({"record_id": first["c_ID"],
                         "reason": "missing genesis block: first block ID "
                                   "is %s, expected 1" % first["c_ID"]})
    for field, expected in _GENESIS_PARENT.items():
        actual = first[field]
        if _as_text(actual) != _as_text(expected):
            failures.append({"record_id": first["c_ID"],
                             "reason": "genesis block %s mismatch: "
                                       "expected %s, found %s"
                                       % (field, expected, actual)})

    # Parent linkage for every subsequent block, final block included.
    parent_refs = {}
    for block in blocks:
        parent_refs.setdefault(block["p_ID"], []).append(block["c_ID"])
    for p_id, children in parent_refs.items():
        if len(children) > 1:
            failures.append({"record_id": p_id,
                             "reason": "duplicate parent reference: blocks "
                                       "%s all reference parent %s"
                                       % (children, p_id)})
    for previous, current in zip(blocks, blocks[1:]):
        expectations = {"p_ID": previous["c_ID"],
                        "p_dtstamp": previous["c_dtstamp"],
                        "p_randomstring": previous["c_randomstring"],
                        "p_hash": previous["c_hash"]}
        for field, expected in expectations.items():
            actual = current[field]
            if _as_text(actual) != _as_text(expected):
                failures.append({"record_id": current["c_ID"],
                                 "reason": "broken parent link: %s is %s, "
                                           "preceding block %s has %s"
                                           % (field, actual,
                                              previous["c_ID"], expected)})

    status = "FAIL" if failures else "PASS"
    result = _audit_result(
        check, status, len(blocks), failures,
        "%d block(s) traced, %d failure(s)" % (len(blocks), len(failures)),
        hash_versions=_count_versions(
            [b["hash_version"] for b in blocks]))
    _print_audit_result(result)
    return result


def auditIntegrity(bbpath="serebo_blackbox\\blackbox.sdb"):
    """Unified read-only integrity audit.

    Runs datalog hash verification, datalog-to-blockchain reconciliation,
    blockchain hash verification and parent-chain verification. Overall
    status is ERROR if any check errors, else FAIL if any check fails,
    else PASS. A failed or incomplete check can never yield PASS.
    """
    checks = [auditDatahash(bbpath),
              auditDataBlockchain(bbpath),
              auditBlockchainHash(bbpath),
              auditBlockchainFlow(bbpath)]
    statuses = [c["status"] for c in checks]
    if "ERROR" in statuses:
        overall = "ERROR"
    elif "FAIL" in statuses:
        overall = "FAIL"
    else:
        overall = "PASS"
    result = {"check": "audit_integrity", "status": overall,
              "checked": sum(c["checked"] for c in checks),
              "failures": [dict(f, check=c["check"])
                           for c in checks for f in c["failures"]],
              "checks": checks,
              "hash_versions": {k: sum(c["hash_versions"].get(k, 0)
                                       for c in checks)
                                for k in {k for c in checks
                                          for k in c["hash_versions"]}},
              "message": "overall %s: %s"
                         % (overall, ", ".join(
                             "%s=%s" % (c["check"], c["status"])
                             for c in checks))}
    print("")
    print("audit_integrity: %s" % overall)
    print("  %s" % result["message"])
    return result


def NTPSign(bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to self-sign (self notarization) SEREBO Black Box using NTP (Network Time Protocol) server.

    Usage:

        python serebo.py ntpsign --bbpath=<path to SEREBO black box> 

    For example:

        python serebo.py ntpsign --bbpath="serebo_blackbox\\blackbox.sdb"

    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    ntp = bb.ntplib.NTPClient()
    rstring = bb.randomString(db, 32)
    response = ntp.request("pool.ntp.org", version=3)
    dtstamp = bb.gmtime(response.tx_time)
    ntp_ip = bb.ntplib.ref_id_to_text(response.ref_id)
    description = ["NTP server (self) notarization",
                   "Seconds Since Epoch: %s" % str(response.tx_time),
                   "NTP Date Time: %s" % str(dtstamp),
                   "NTP Server IP: %s" % str(ntp_ip)]
    description = " | ".join(description)
    rdata = bb.insertFText(db, rstring, description)
    print("")
    print("Self-Signing / Self-Notarization ...")
    print("")
    rdat = {"SEREBO Black Box": db,
            "Black Box Path": str(db.path),
            "Date Time Stamp": str(rdata["DateTimeStamp"]),
            "Random String": str(rstring),
            "Seconds Since Epoch": str(response.tx_time),
            "NTP Date Time": str(dtstamp),
            "NTP Server IP": str(ntp_ip)}
    return rdat

def viewNTPNotarizations(bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to view all self-notarization(s) by NTP time server for this SEREBO Black Box - This does not insert a record into SEREBO Black Box.

    Usage:

        python serebo.py viewntpnote --bbpath=<path to SEREBO black box> 

    For example:

        python serebo.py viewntpnote --bbpath="serebo_blackbox\\blackbox.sdb"

    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    print("")
    print("Black Box Path: %s" % str(bbpath))
    sqlstmt = """select dtstamp, data, description from datalog where description like 'NTP server (self) notarization%'"""
    print("")
    print("Self-Notarization(s) by NTP Time Server(s) ...")
    rdat = []
    for row in db.cur.execute(sqlstmt):
        description = [x.strip() for x in str(row[2]).split("|")]
        tempD = {"Date Time Stamp": str(row[0]),
                 "Random Code": str(row[1]),
                 "NTP Seconds Since Epoch": description[1],
                 "NTP Date Time": description[2],
                 "NTP Server IP": description[3]}
        rdat.append(tempD)
    return rdat

def dumpHash(filepath, bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to write out record hash from SEREBO Black Box into a file - This does not insert a record into SEREBO Black Box.

    Usage: 

        python serebo.py dumphash --filepath=<output file path> --bbpath=<path to SEREBO black box>

    For example:

        python serebo.py dumphash --filepath=sereboBB_hash --bbpath="serebo_blackbox\\blackbox.sdb"

    @param filepath String: Output file path. 
    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    filepath = str(filepath)
    filepath = bb.absolutePath(filepath)
    outf = open(filepath, "w")
    sqlstmt = "select ID, dtstamp, hash from datalog"
    count = 0
    for row in db.cur.execute(sqlstmt):
        data = " | ".join([str(row[0]), str(row[1]), str(row[2])])
        outf.write(data + "\n")
        count = count + 1
    outf.close()
    print("")
    print("Dump SEREBO Black Box Data Log Hashes ...")
    print("")
    rdat = {"SEREBO Black Box": db,
            "Black Box Path": str(db.path),
            "Output File Path": filepath,
            "Number of Records": str(count)}
    return rdat

def checkHash(filepath, bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to compare record hash from SEREBO Black Box with that in a hash file. This does not insert a record into SEREBO Black Box.

    Usage: 

        python serebo.py checkhash --filepath=<path to hash file> --bbpath=<path to SEREBO black box>

    For example:

        python serebo.py checkhash --filepath=sereboBB_hash --bbpath="serebo_blackbox\\blackbox.sdb"

    @param filepath String: File path to hash file.
    @param bbpath String: Path to SEREBO black box. Default = 
    "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    filepath= str(filepath)
    filepath = bb.absolutePath(filepath)
    print("")
    print("Compare record hash from SEREBO Black Box with that in a hash file...")
    print("")
    hf = open(filepath, "r")
    for record in hf:
        record = [str(d.strip()) for d in record[:-1].split("|")]
        ID = record[0]
        dtstamp = record[1]
        thash = record[2]
        sqlstmt = """select hash from datalog where ID='%s' and dtstamp='%s'""" % (ID, dtstamp)
        dhash = [row for row in db.cur.execute(sqlstmt)][0][0]
        dhash = str(dhash)
        if thash == dhash:
            print("Verified record %s hash between Data Log and Hash file" % ID)
        else:
            print("ERROR in record %s" % ID)
            print("Hash in Hash File: %s" % thash)
            print("Hash in Data Log: %s" % dhash)
    return {}

def backup(filepath="blackbox_backup.sdb",
           bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to backup SEREBO Black Box - This does not insert a record into SEREBO Black Box.

    Usage:

        python serebo.py backup --filepath=<path for backed-up SEREBO black box> --bbpath=<path to SEREBO black box> 

    For example:

        python serebo.py backup --filepath="blackbox_backup.sdb" --bbpath="serebo_blackbox\\blackbox.sdb"

    @param filepath String: Path for backed-up SEREBO black box. Default = "blackbox_backup.sdb"
    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    print("")
    print("Backup SEREBO Black Box ...")
    print("")
    try:
        (bbpath, filepath) = bb.backup(bbpath, filepath)
    except bb.BackupError as exc:
        print("ERROR: %s" % exc)
        return {"Error": str(exc), "check": "backup", "status": "FAIL"}
    return {"Black Box Path": bbpath, "Backup Path": filepath}


def restore(filepath="blackbox_backup.sdb",
            bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to restore a SEREBO Black Box backup - This does not insert a record into SEREBO Black Box. The destination must not already exist; the restored database is audited and the audit result reported.

    Usage:

        python serebo.py restore --filepath=<path of backed-up SEREBO black box> --bbpath=<path for restored SEREBO black box>

    @param filepath String: Path of backed-up SEREBO black box. Default = "blackbox_backup.sdb"
    @param bbpath String: Path for restored SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    print("")
    print("Restore SEREBO Black Box ...")
    print("")
    audit_holder = {}

    def verify_restored(temp_path):
        # SEREBO integrity verification before publication (BB-03-C01):
        # a tampered-but-SQLite-valid backup is never published at the
        # destination and never reported as successfully restored.
        audit = auditIntegrity(temp_path)
        audit_holder["audit"] = audit
        if audit["status"] != "PASS":
            raise bb.BackupError(
                "restored database failed SEREBO integrity audit "
                "(%s); destination not created" % audit["status"])

    try:
        (filepath, bbpath) = bb.restore(filepath, bbpath,
                                        verify=verify_restored)
    except bb.BackupError as exc:
        print("ERROR: %s" % exc)
        return {"Error": str(exc), "check": "restore", "status": "FAIL",
                "Audit": audit_holder.get("audit", {}).get("status")}
    return {"Backup Path": filepath, "Black Box Path": bbpath,
            "check": "restore", "status": "PASS",
            "Audit": audit_holder["audit"]["status"]}

def dump(dumpfolder=".", prefix="dumpBB", 
         bbpath="serebo_blackbox\\blackbox.sdb"):
    """!
    Function to dump individual data tables from SEREBO Black Box into text files - This does not insert a record into SEREBO Black Box.

    Usage:

        python serebo.py dump --dumpfolder=<folder to save dump files> --prefix=<prefix for individual dump files> --bbpath=<path to SEREBO black box>

    For example:

        python serebo.py dump --dumpfolder="." --prefix="dumpBB" --bbpath="serebo_blackbox\\blackbox.sdb"

    @param dumpfolder String: Folder to save dump files. Default = "." (current working directory).
    @param prefix String: Prefix for individual dump files. Default = "dumpBB".
    @param bbpath String: Path to SEREBO black box. Default = "serebo_blackbox\\blackbox.sdb".
    """
    db = bb.connectDB(bbpath)
    tableSet = {"metadata": ["key", "value"],
                "notary": ["dtstamp", 
                           "alias",
                           "owner",
                           "email",
                           "notaryDTS",
                           "notaryAuthorization",
                           "notaryURL"],
                "systemdata": ["dtstamp", "key", "value"],
                "datalog": ["dtstamp",
                            "hash",
                            "data",
                            "description"],
                "blockchain": ["c_ID", "c_dtstamp",
                               "c_randomstring", "c_hash",
                               "p_ID", "p_dtstamp",
                               "p_randomstring", "p_hash", "data"],
                "eventlog": ["dtstamp", "fID", "description"],
                "eventlog_datamap": ["dtstamp", "fID", 
                                     "key", "value"]}
    print("")
    print("Dump out data (text backup) from SEREBO Black Box ...")
    print("")
    for tableName in tableSet:
        outputfile = [dumpfolder, 
                      prefix + "_" + tableName + ".csv"]
        outputfile = os.sep.join(outputfile)
        (outputfile, count) = bb.dumpTable(db, tableName, 
                                           tableSet[tableName], 
                                           outputfile)
        print("%s table dumped into %s" % (tableName, outputfile))
        print("Number of records dumped: %s" % count)
        print("")
    return {}


if __name__ == "__main__":
    # Argument Parser
    parser = argparse.ArgumentParser()
    parser.add_argument("command", type=str, help="SEREBO command")
    parser.add_argument("-bb", "--bbpath", type=str, default="serebo_blackbox\\blackbox.sdb", help="Path to SEREBO blackbox")
    parser.add_argument("-d", "--description", type=str, default="NA", help="Explanation string for this entry")
    parser.add_argument("-dp", "--dumpfolder", type=str, default=".", help="Folder to dump files")
    parser.add_argument("-f", "--filepath", type=str, default=None, help="Path of file")
    parser.add_argument("-l", "--length", type=int, default=10, help="Length of item to generate")
    parser.add_argument("-m", "--message", type=str, help="Text string to be processed")
    parser.add_argument("-mo", "--mode", type=str, default="like", help="Type of processing mode")
    parser.add_argument("-p", "--prefix", type=str, default="dumpBB", help="Name to prefix output files")
    args = parser.parse_args()

    # Command Routers
    if args.command.lower() == "audit_blockchainflow": result = auditBlockchainFlow(args.bbpath)
    elif args.command.lower() == "audit_blockchainhash": result = auditBlockchainHash(args.bbpath)
    elif args.command.lower() == "audit_count": result = auditCount(args.bbpath)
    elif args.command.lower() == "audit_data_blockchain": result = auditDataBlockchain(args.bbpath)
    elif args.command.lower() == "audit_datahash": result = auditDatahash(args.bbpath)
    elif args.command.lower() == "audit_integrity": result = auditIntegrity(args.bbpath)
    elif args.command.lower() == "backup": result = backup(args.filepath, args.bbpath)
    elif args.command.lower() == "restore": result = restore(args.filepath, args.bbpath)
    elif args.command.lower() == "checkhash": result = checkHash(args.filepath, args.bbpath)
    elif args.command.lower() == "dump": result = dump(args.dumpfolder, args.prefix, args.bbpath)
    elif args.command.lower() == "dumphash": result = dumpHash(args.filepath, args.bbpath)
    elif args.command.lower() == "fhash": result = fileHash(args.filepath)
    elif args.command.lower() == "init": result = initialize(args.bbpath)
    elif args.command.lower() == "intext": result = insertText(args.message, args.description, args.bbpath)
    elif args.command.lower() == "localcode": result = localCode(args.length, args.description, args.bbpath)
    elif args.command.lower() == "localdts": result = localDTS(args.bbpath)
    elif args.command.lower() == "logfile": result = logFile(args.filepath, args.description, args.bbpath)
    elif args.command.lower() == "ntpsign": result = NTPSign(args.bbpath)
    elif args.command.lower() == "searchdesc": result = searchDescription(args.message, args.mode, args.bbpath)
    elif args.command.lower() == "searchfile": result = searchFile(args.filepath, args.bbpath)
    elif args.command.lower() == "searchmsg": result = searchMessage(args.message, args.mode, args.bbpath)
    elif args.command.lower() == "selfsign": result = selfSign(args.bbpath)
    elif args.command.lower() == "shash": result = stringHash(args.message, args.bbpath)
    elif args.command.lower() == "sysdata": result = systemData()
    elif args.command.lower() == "sysrecord": result = systemRecord(args.bbpath)
    elif args.command.lower() == "viewselfnote": result = viewSelfNotarizations(args.bbpath)
    elif args.command.lower() == "viewntpnote": result = viewNTPNotarizations(args.bbpath)
    else: result = {"Error": "Command not recognized",
                    "Command": args.command.lower(),
                    "--bbpath": args.bbpath,
                    "--description": args.description,
                    "--filepath": args.filepath,
                    "--length": args.length,
                    "--message": args.message,
                    "--mode": args.mode}

    # Results Display
    if isinstance(result, dict) and result.get("check", "").startswith("audit_"):
        sys.exit(0 if result.get("status") == "PASS" else 1)
    if isinstance(result, dict) and result.get("check") in ("backup", "restore"):
        for key in result:
            print("%s: %s" % (str(key), str(result[key])))
        sys.exit(0 if result.get("status") != "FAIL" else 1)
    for key in result: 
        try:
            print("%s: %s" % (str(key), str(result[key])))
        except TypeError:
            for row in result:
                for k2 in row:
                    print("%s: %s" % (str(k2), str(row[k2])))
            print("")
    """
"audit_notarizebb": auditNotarizeBB,
"audit_register": auditRegister,
"changealias": changeAlias,
"notarizebb": notarizeBlackbox,
"register": registerBlackbox,
"viewsnnote": viewNotaryNotarizations,
"viewreg": viewRegistration
    """
