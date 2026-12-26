#!/usr/bin/env python3
"""SEREBO-EX-01: research workflow demonstration via the SEREBO CLI.

Every SEREBO interaction is an external `serebo.py` command-line
invocation (subprocess, argument list, no shell). This script never
imports SEREBO modules, calls its Python API, or touches the
database directly. Python is used only for the ANOVA calculation,
report preparation and command orchestration.

Run from anywhere:

    python examples/anova_demo/anova_demo.py

Artefacts go to examples/anova_demo/output/ and are never
overwritten. The dataset is illustrative, not genuine experimental
evidence. Standard library only.
"""
import argparse
import csv
import json
import math
import os
import statistics
import subprocess
import sys
from datetime import datetime, timezone

EXAMPLE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(EXAMPLE_DIR))
SEREBO_CLI = os.path.join(REPO_ROOT, "serebo.py")

ALPHA = 0.05


# ---------------------------------------------------------------- ANOVA
def _betacf(a, b, x):
    """Continued fraction for the incomplete beta function."""
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < 1e-300:
        d = 1e-300
    d = 1.0 / d
    h = d
    for m in range(1, 201):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1.0 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1.0 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-14:
            break
    return h


def _regularized_beta(x, a, b):
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def one_way_anova(groups):
    """One-way ANOVA. groups: {name: [values]} -> result dict."""
    names = sorted(groups)
    all_values = [v for name in names for v in groups[name]]
    grand_mean = statistics.fmean(all_values)
    ss_between = sum(len(groups[n]) * (statistics.fmean(groups[n])
                                       - grand_mean) ** 2 for n in names)
    ss_within = sum((v - statistics.fmean(groups[n])) ** 2
                    for n in names for v in groups[n])
    df_between = len(names) - 1
    df_within = len(all_values) - len(names)
    f_stat = (ss_between / df_between) / (ss_within / df_within)
    # p = P(F > f) via the regularized incomplete beta function.
    x = df_within / (df_within + df_between * f_stat)
    p_value = _regularized_beta(x, df_within / 2.0, df_between / 2.0)
    return {"f_statistic": f_stat, "df_between": df_between,
            "df_within": df_within, "p_value": p_value,
            "ss_between": ss_between, "ss_within": ss_within}


def load_dataset(path):
    groups = {}
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            groups.setdefault(row["group"], []).append(float(row["response"]))
    return groups


def stage(number, title):
    print("\n=== Stage %d: %s ===" % (number, title))


def run_cli(*cli_args):
    """Invoke serebo.py; echo the command; fail loudly on error."""
    command = [sys.executable, SEREBO_CLI] + list(cli_args)
    print("$ python serebo.py " + " ".join(
        '"%s"' % a if " " in a else a for a in cli_args))
    proc = subprocess.run(command, capture_output=True, text=True)
    for line in proc.stdout.splitlines():
        if line.strip():
            print("  " + line)
    if proc.returncode != 0:
        if proc.stderr.strip():
            print(proc.stderr.strip(), file=sys.stderr)
        raise RuntimeError(
            "SEREBO CLI command failed (exit %d): %s"
            % (proc.returncode, " ".join(cli_args)))
    return proc.stdout


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",
                        default=os.path.join(EXAMPLE_DIR, "output"),
                        help="artefact directory (default output/)")
    args = parser.parse_args(argv)
    output_dir = os.path.abspath(args.output_dir)
    dataset_path = os.path.join(EXAMPLE_DIR, "anova_data.csv")
    script_path = os.path.abspath(__file__)
    bbpath = os.path.join(output_dir, "anova_blackbox.sdb")
    backup_path = os.path.join(output_dir, "anova_blackbox_backup.sdb")
    restored_path = os.path.join(output_dir, "anova_blackbox_restored.sdb")
    report_path = os.path.join(output_dir, "anova_report.json")

    if not os.path.isfile(SEREBO_CLI):
        print("ERROR: serebo.py not found at %s" % SEREBO_CLI)
        return 1
    if not os.path.isfile(dataset_path):
        print("ERROR: dataset missing: %s" % dataset_path)
        return 1
    existing = [p for p in (bbpath, backup_path, restored_path,
                            report_path) if os.path.exists(p)]
    if existing:
        print("ERROR: artefacts already exist; refusing to overwrite "
              "evidence:")
        for path in existing:
            print("  %s" % path)
        print("Move/delete them or pass --output-dir elsewhere.")
        return 1
    os.makedirs(output_dir, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()

    try:
        stage(1, "Initialise Black Box (CLI: init)")
        run_cli("init", "--bbpath", bbpath)

        stage(2, "Record research context (CLI: intext)")
        context = {
            "title": "One-way ANOVA demonstration (SEREBO-EX-01)",
            "purpose": "Record, audit, back up and restore evidence "
                       "of a scientific computing workflow via CLI",
            "dataset": "anova_data.csv (illustrative, deterministic; "
                       "not genuine experimental evidence)",
            "method": "One-way ANOVA, three independent groups",
            "alpha": ALPHA, "execution_utc": started,
        }
        run_cli("intext", "--message",
                json.dumps(context, sort_keys=True),
                "--description", "Research context: ANOVA demonstration",
                "--bbpath", bbpath)

        stage(3, "Record input evidence (CLI: logfile)")
        for path, role in ((dataset_path, "input dataset"),
                           (script_path, "analysis script")):
            run_cli("logfile", "--filepath", path,
                    "--description",
                    "Research input (%s): %s"
                    % (role, os.path.basename(path)),
                    "--bbpath", bbpath)
        print("Note: logfile records a file hash as evidence; it does "
              "not store the file. Keep the originals separately.")

        stage(4, "Record computational environment (CLI: sysrecord)")
        run_cli("sysrecord", "--bbpath", bbpath)
        print("Environment evidence is context, not a reproducibility "
              "guarantee.")

        stage(5, "Perform one-way ANOVA (Python, no SEREBO)")
        groups = load_dataset(dataset_path)
        descriptives = {
            name: {"n": len(v), "mean": statistics.fmean(v),
                   "sd": statistics.stdev(v)}
            for name, v in sorted(groups.items())}
        for name, s in descriptives.items():
            print("  %-12s n=%d mean=%.4f sd=%.4f"
                  % (name, s["n"], s["mean"], s["sd"]))
        anova = one_way_anova(groups)
        interpretation = (
            "Reject H0 at alpha=%.2f: group means differ "
            "significantly." % ALPHA if anova["p_value"] < ALPHA else
            "Fail to reject H0 at alpha=%.2f." % ALPHA)
        print("  F(%d, %d) = %.4f, p = %.4g"
              % (anova["df_between"], anova["df_within"],
                 anova["f_statistic"], anova["p_value"]))
        print(" ", interpretation)

        stage(6, "Record analytical evidence (CLI: intext + logfile)")
        report = {"dataset": os.path.basename(dataset_path),
                  "alpha": ALPHA, "descriptives": descriptives,
                  "anova": anova, "interpretation": interpretation,
                  "status": "complete"}
        with open(report_path, "w") as handle:
            json.dump(report, handle, indent=2, sort_keys=True)
        run_cli("intext", "--message",
                json.dumps(report, sort_keys=True),
                "--description",
                "Analytical evidence: ANOVA parameters, descriptives, "
                "results, interpretation",
                "--bbpath", bbpath)
        run_cli("logfile", "--filepath", report_path,
                "--description", "Analysis output: anova_report.json",
                "--bbpath", bbpath)

        stage(7, "Integrity audit, original (CLI: audit_integrity)")
        run_cli("audit_integrity", "--bbpath", bbpath)
        print("Original Black Box audit: PASS")

        stage(8, "Backup and restoration (CLI: backup, restore)")
        run_cli("backup", "--filepath", backup_path,
                "--bbpath", bbpath)
        run_cli("restore", "--filepath", backup_path,
                "--bbpath", restored_path)
        stage(9, "Integrity audit, restored (CLI: audit_integrity)")
        run_cli("audit_integrity", "--bbpath", restored_path)
        print("Restored Black Box audit: PASS")
    except RuntimeError as exc:
        print("DEMONSTRATION FAILED: %s" % exc)
        return 1

    print("\n=== Demonstration complete: PASS ===")
    print("Artefacts in:", output_dir)
    for path in (bbpath, backup_path, restored_path, report_path):
        print("  %s" % path)
    print("Audit PASS proves the record is untampered, not that the "
          "analysis is scientifically valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
