"""SEREBO-EX-01: CLI-only demonstration tests (no SEREBO API use)."""
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = os.path.join(REPO, "examples", "anova_demo", "anova_demo.py")
CLI = os.path.join(REPO, "serebo.py")


class AnovaDemoCliTest(unittest.TestCase):
    def test_demo_is_cli_only(self):
        source = open(DEMO).read()
        self.assertNotIn("import serebo", source)
        self.assertNotIn("sqlite3", source)
        self.assertIn("subprocess", source)

    def test_full_workflow_via_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, DEMO, "--output-dir", tmp],
                capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("F(2, 21) = 48.0000", proc.stdout)
            self.assertIn("Demonstration complete: PASS", proc.stdout)
            for name in ("anova_blackbox.sdb",
                         "anova_blackbox_backup.sdb",
                         "anova_blackbox_restored.sdb",
                         "anova_report.json"):
                self.assertTrue(os.path.isfile(os.path.join(tmp, name)))
            # Audit original and restored through the CLI itself.
            for name in ("anova_blackbox.sdb",
                         "anova_blackbox_restored.sdb"):
                audit = subprocess.run(
                    [sys.executable, CLI, "audit_integrity",
                     "--bbpath", os.path.join(tmp, name)],
                    capture_output=True, text=True)
                self.assertEqual(audit.returncode, 0, audit.stdout)
            # Second run refuses to overwrite evidence.
            again = subprocess.run(
                [sys.executable, DEMO, "--output-dir", tmp],
                capture_output=True, text=True)
            self.assertEqual(again.returncode, 1)


if __name__ == "__main__":
    unittest.main()
