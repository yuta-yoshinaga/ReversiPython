import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("check_versions.py")


class CheckVersionsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.data = self.root / "data"
        self.data.mkdir()
        (self.root / ".python-version").write_text("3.12.15\n")
        (self.root / "requirements.txt").write_text("Django==5.2.20\n")
        self.python = [{"cycle": "3.12", "eol": "2028-10-31", "latest": "3.12.16", "lts": False}]
        self.django = [{"cycle": "5.2", "eol": "2028-04-01", "latest": "5.2.21", "lts": True}]
        self.save()

    def tearDown(self):
        self.temp.cleanup()

    def save(self):
        (self.data / "python.json").write_text(json.dumps(self.python))
        (self.data / "django.json").write_text(json.dumps(self.django))

    def invoke(self, today="2026-01-01"):
        return subprocess.run([sys.executable, str(SCRIPT), "--today", today, "--data-dir", str(self.data), "--root", str(self.root)], capture_output=True, text=True)

    def test_python_patch_update_and_lts_date(self):
        self.django.append({"cycle": "6.0", "eol": False, "latest": "6.0.1", "lts": "2026-01-01"})
        self.django.append({"cycle": "6.2", "eol": False, "latest": "6.2.1", "lts": "2025-12-31"})
        self.save()
        result = self.invoke("2026-01-01")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("3.12.15", result.stdout)
        self.assertIn("3.12.16", result.stdout)
        self.assertIn("6.2", result.stdout)
        self.assertNotIn("6.0", result.stdout)

    def test_eol_365_and_366_day_boundaries(self):
        self.django[0]["eol"] = "2027-01-01"
        self.save()
        self.assertIn("Django", self.invoke("2026-01-01").stdout)
        self.django[0]["eol"] = "2027-01-02"
        self.save()
        self.assertNotIn("Django `", self.invoke("2026-01-01").stdout)

    def test_ended_support_and_boolean_eol(self):
        self.python[0]["eol"] = True
        self.django[0]["eol"] = "2025-12-31"
        self.save()
        result = self.invoke()
        self.assertIn("サポート終了済み", result.stdout)
        self.assertEqual(result.returncode, 0)

    def test_no_action_is_empty(self):
        self.python[0]["latest"] = "3.12.15"
        self.python[0]["eol"] = "2028-10-31"
        self.django[0]["eol"] = False
        self.save()
        result = self.invoke()
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_numeric_series_order(self):
        (self.root / "requirements.txt").write_text("Django==3.9.1\n")
        self.django.extend([
            {"cycle": "3.9", "eol": False, "latest": "3.9.1", "lts": True},
            {"cycle": "3.14", "eol": False, "latest": "3.14.1", "lts": True},
        ])
        self.save()
        self.assertIn("3.14", self.invoke().stdout)
        self.assertNotIn("LTS 系列 `3.9`", self.invoke().stdout)

    def test_failures_return_one(self):
        cases = []
        (self.data / "python.json").write_text("{")
        cases.append("malformed json")
        for label in cases:
            with self.subTest(label=label):
                result = self.invoke()
                self.assertEqual(result.returncode, 1)
                self.assertTrue(result.stderr)
        (self.data / "python.json").write_text("[]")
        result = self.invoke()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Python 3.12 系列", result.stderr)
        self.python = [{"cycle": "3.12", "latest": "bad", "lts": False}]
        self.save()
        self.assertEqual(self.invoke().returncode, 1)
        for broken_version in ("bad\n", "3.12\n", "python-3.12.15\n"):
            with self.subTest(version=broken_version):
                (self.root / ".python-version").write_text(broken_version)
                result = self.invoke()
                self.assertEqual(result.returncode, 1)
                self.assertIn(".python-version", result.stderr)


if __name__ == "__main__":
    unittest.main()
