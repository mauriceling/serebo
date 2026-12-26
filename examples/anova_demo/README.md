# SEREBO Research Workflow Demonstration (EX-01)

## Purpose

A complete, executable demonstration of **SEREBO Black Box through
its `serebo.py` command-line interface**: a one-way ANOVA workflow
whose context, inputs, environment and results are recorded as
tamper-evident evidence, then audited, backed up and restored.

Every SEREBO interaction is an external CLI invocation. The demo
script never imports SEREBO modules, calls its Python API, or
touches the database directly; Python is used only for the ANOVA
calculation, report preparation and command orchestration
(`subprocess`, argument lists, no shell, exit codes checked).

## Scenario and dataset

`anova_data.csv`: three independent groups (`control`,
`treatment_a`, `treatment_b`), eight fixed observations each,
columns `group,response`. Illustrative and deterministic — **not**
genuine experimental evidence. No network or external data.

## Prerequisites and execution

Python 3, standard library only. From anywhere (the script locates
`serebo.py` relative to itself):

```bash
python examples/anova_demo/anova_demo.py
```

Windows: `python examples\anova_demo\anova_demo.py`. Artefacts go
to `examples/anova_demo/output/` (`--output-dir` to change); if
they already exist the script refuses to overwrite evidence.

## Statistical method and result

Group descriptives plus one-way ANOVA; p-value from the regularized
incomplete beta function (standard library only), validated during
development against SciPy `f_oneway` (not a runtime dependency):

```
control      n=8 mean=5.0500 sd=0.2449
treatment_a  n=8 mean=6.2500 sd=0.2449
treatment_b  n=8 mean=5.6500 sd=0.2449
F(2, 21) = 48.0000, p = 1.47e-08
Reject H0 at alpha=0.05: group means differ significantly.
```

## SEREBO CLI commands used

Discovered from `python serebo.py --help` and the command router;
all required operations exist in the CLI — no capability gap was
found. Actual sequence (paths abbreviated):

```bash
python serebo.py init --bbpath output/anova_blackbox.sdb
python serebo.py intext --message "<research context JSON>" \
    --description "Research context: ANOVA demonstration" \
    --bbpath output/anova_blackbox.sdb
python serebo.py logfile --filepath anova_data.csv \
    --description "Research input (input dataset): anova_data.csv" \
    --bbpath output/anova_blackbox.sdb
python serebo.py logfile --filepath anova_demo.py \
    --description "Research input (analysis script): anova_demo.py" \
    --bbpath output/anova_blackbox.sdb
python serebo.py sysrecord --bbpath output/anova_blackbox.sdb
python serebo.py intext --message "<analytical evidence JSON>" \
    --description "Analytical evidence: ..." \
    --bbpath output/anova_blackbox.sdb
python serebo.py logfile --filepath output/anova_report.json \
    --description "Analysis output: anova_report.json" \
    --bbpath output/anova_blackbox.sdb
python serebo.py audit_integrity --bbpath output/anova_blackbox.sdb
python serebo.py backup --filepath output/anova_blackbox_backup.sdb \
    --bbpath output/anova_blackbox.sdb
python serebo.py restore --filepath output/anova_blackbox_backup.sdb \
    --bbpath output/anova_blackbox_restored.sdb
python serebo.py audit_integrity \
    --bbpath output/anova_blackbox_restored.sdb
```

The script echoes each command as `$ python serebo.py ...` before
running it and stops with a failure report if any exit code is
non-zero (audit/backup/restore exit 1 on FAIL).

## Evidence recorded

Research context (title, purpose, dataset identity, method, alpha,
execution time); file hashes of dataset, script and report;
computational environment (`sysrecord`); analytical evidence
(parameters, descriptives, ANOVA result, interpretation, status).
Anything merely printed (stage banners, descriptives table) is not
evidence unless also recorded above.

## Audit, backup, restoration

`audit_integrity` runs the read-only integrity checks and exits 0
only on PASS. `backup`/`restore` use the BB-03 verified mechanism;
restore publishes to a separate destination only after its own
integrity verification, and the demo then audits the restored box
again explicitly. The original is never overwritten.

## Artefacts and inspection

`output/` holds `anova_blackbox.sdb`, `anova_blackbox_backup.sdb`,
`anova_blackbox_restored.sdb`, `anova_report.json` (git-ignored).
Inspect with supported CLI tools, e.g.:

```bash
python serebo.py searchdesc --message "Research context" \
    --bbpath examples/anova_demo/output/anova_blackbox.sdb
python serebo.py checkhash \
    --filepath examples/anova_demo/anova_data.csv \
    --bbpath examples/anova_demo/output/anova_blackbox.sdb
```

## Limitations

- **Evidence recording ≠ data preservation.** `logfile` records a
  hash, not the file. Keep originals separately.
- **Integrity ≠ occurrence or validity.** Audit PASS proves the
  record is untampered since writing — not that events happened as
  described, and not that the statistics are scientifically valid.
- **Tamper-evident ≠ tamper-proof.** Alteration is detectable, not
  prevented.
- **Environment recording ≠ reproducibility.** `sysrecord` is
  context, not a guarantee of identical reruns.
