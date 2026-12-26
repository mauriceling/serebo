# AGENTS.md — SEREBO Black Box

Operating notes for agents working on SEREBO Black Box (`serebo.py`,
`serebo_blackbox/`). Project owner: Maurice (final authority).
Technical architect / independent reviewer: Colin.

## Integrity auditing (SEREBO-BB-01)
- Audits are strictly read-only: they open the database with SQLite
  `mode=ro`, never create a missing database, and return structured
  PASS/FAIL/ERROR results. A failed or incomplete check never yields
  PASS. CLI audit commands exit 0 on PASS, 1 otherwise.
- `audit_integrity` aggregates datahash, count, data-blockchain,
  blockchain-hash and blockchain-flow checks.

## Hash versions (SEREBO-BB-02 / BB-02R)
- Version 1: original 12-digest composite over concatenated fields.
  Historical records are never rewritten or reclassified.
- Version 2: the same 12 algorithms applied independently to a
  canonical input (domain prefix, kind, 8-byte big-endian
  length-prefixed UTF-8 fields; see `SereboDB.digests_v2`). Digests
  are stored separately and labelled in `hash_digests`; legacy hash
  columns hold the canonical `v2:md5=...;...;blake2s=...`
  representation. Audits verify all 12 digests; any missing,
  malformed or mismatched digest fails the record.
- `hash_version` columns are additive, default 1, migrated on
  writable open. Pre-column databases audit read-only as v1.
- Mixed v1/v2 databases are supported. A PASS over v1 records does
  not imply v2 guarantees for them.

## Backup and restoration (SEREBO-BB-03)
- `backup` / `restore` use SQLite's online backup API
  (`sqlite3.Connection.backup()`), not file copying. Rollback-journal
  and WAL databases are supported, including with active connections;
  the Black Box need not be closed first.
- Source is opened read-only and never modified. Source and result
  are validated as Black Boxes (`datalog`/`blockchain` tables plus
  `PRAGMA integrity_check`) before success is reported.
- Copies are written to a temporary file in the destination
  directory and published only after verification, atomically and
  without clobbering (`os.link`, which fails if the destination
  exists, including one created concurrently; POSIX and
  Windows/NTFS). Failure raises `BackupError`, cleans up the
  temporary file, and never reports success.
- Existing destinations are never overwritten, for backup or
  restore. To replace a database: restore to a new path, audit it
  (`restore` runs `auditIntegrity` automatically), then move it into
  place manually.
- Restoration preserves schema, v1/v2 records and historical hashes
  without rewriting; normal insertion works afterwards.
- Contract distinction (BB-03-C01): `bb.restore()` guarantees SQLite
  structural validation only. The public `serebo.restore()` (and CLI
  `restore`) additionally verifies SEREBO integrity via
  `auditIntegrity` on the restored copy *before* publication; a
  SQLite-valid but tampered backup fails, is not published at the
  destination, and is never reported as successfully restored.

## Atomic recording and concurrency (SEREBO-BB-04)
- One recording (`insertData`) is one transaction across datalog,
  blockchain, hash_digests, eventlog and eventlog_datamap. Failure at
  any stage rolls back all of it; a failed recording can never be
  committed accidentally afterwards. Exceptions propagate.
- Owned path (no caller transaction): `BEGIN IMMEDIATE` takes the
  write lock before the parent block is read, serialising concurrent
  writers so every block references the actual preceding block — no
  forks. Writable connections use a 30s busy timeout; a lock that
  still cannot be acquired raises `sqlite3.OperationalError`, never a
  silent discard.
- Caller-transaction path: a savepoint scopes rollback/release to
  this recording only; the caller's transaction is never committed
  or rolled back by `insertData`. Parent-read safety then rests on
  the caller's lock.
- Recording mode is validated (`text`/`ftext`/`file`) before any
  database modification; unsupported modes raise `ValueError`.

## Example workflow (SEREBO-EX-01)
- `examples/anova_demo/anova_demo.py` demonstrates a complete
  research workflow (context, input hashes, environment, ANOVA
  results, audit, backup/restore) through the `serebo.py` CLI
  ONLY: no SEREBO imports, Python API calls or direct database
  access in the example. Run: `python examples/anova_demo/anova_demo.py`
  (any cwd). Artefacts land in `examples/anova_demo/output/`
  (git-ignored) and are never overwritten. Dataset illustrative.
  Core BB-01..BB-04 code must not be changed for the example.

## Constraints
- No commit, push, merge, tag or pull request without Maurice's
  explicit authorisation.
- Touch only files an assignment authorises; do not begin the next
  assignment unprompted.
- Tests: `python -m unittest discover -s tests -v` (temporary
  databases only; never modify genuine Black Boxes in tests).
