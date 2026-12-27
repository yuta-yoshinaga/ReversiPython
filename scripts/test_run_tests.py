import importlib.util
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("run_tests.py")
spec = importlib.util.spec_from_file_location("run_tests", SCRIPT)
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.project = self.root / "project"
        (self.project / "reversi" / "test").mkdir(parents=True)
        (self.project / "reversi" / "model").mkdir()
        (self.project / "reversi" / "model" / "__init__.py").write_text("value = 1\n")
        (self.project / "scripts").mkdir()
        (self.project / "reversi" / "test" / "__init__.py").write_text("")
        self.script = self.project / "scripts" / "run_tests.py"
        self.script.write_text(SCRIPT.read_text())
        for name in runner.EXPECTED:
            (self.project / "reversi" / "test" / (name + ".py")).write_text("")

    def tearDown(self):
        self.temp.cleanup()

    def invoke(self, module, timeout=1.5):
        return subprocess.run([sys.executable, str(self.script), "--timeout", str(timeout), module],
                              cwd=self.project, text=True, capture_output=True)

    def test_module_result_conditions(self):
        cases = [
            ("exit status", "print('TEST CASE1 OK'); print('TEST CASE2 OK'); import sys; sys.exit(3)",
             "exit status 3", "expected"),
            ("NG output", "print('TEST CASE1 OK'); print('TEST CASE2 OK'); print('TEST CASE3 NG mismatch')",
             "NG output", "expected"),
            ("bare NG output", "print('TEST CASE1 OK'); print('TEST CASE2 OK'); print('TEST CASE21 NG')",
             "NG output", "expected"),
            ("count low", "print('TEST CASE1 OK')", "expected 2 OK cases, got 1", None),
            ("count high", "print('TEST CASE1 OK'); print('TEST CASE2 OK'); print('TEST CASE3 OK')",
             "expected 2 OK cases, got 3", None),
        ]
        for label, body, required, forbidden in cases:
            with self.subTest(label=label):
                (self.project / "reversi" / "test" / "ReversiPointTest.py").write_text(body)
                result = self.invoke("ReversiPointTest")
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(required, result.stdout)
                if forbidden:
                    self.assertNotIn(forbidden, result.stdout)
                if label == "NG output":
                    self.assertIn("TEST CASE3 NG mismatch", result.stdout)
                if label == "bare NG output":
                    self.assertIn("TEST CASE21 NG", result.stdout)

    def test_timeout_reason_and_deadline(self):
        (self.project / "reversi" / "test" / "ReversiPointTest.py").write_text(
            "import time; print('TEST CASE1 OK', flush=True); print('TEST CASE2 OK', flush=True); time.sleep(30)")
        start = time.monotonic()
        result = self.invoke("ReversiPointTest", 1)
        elapsed = time.monotonic() - start
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("timed out", result.stdout)
        self.assertLess(elapsed, 10)

    def test_coverage_without_json_leaves_no_data_files(self):
        (self.project / "reversi" / "test" / "ReversiPointTest.py").write_text(
            "import model; print('TEST CASE1 OK'); print('TEST CASE2 OK')")
        command = [sys.executable, str(self.script), "--coverage", "ReversiPointTest"]
        result = subprocess.run(command, cwd=self.project, text=True, capture_output=True)
        if result.returncode == 2:
            self.assertIn("coverage is required", result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((self.project / "coverage.json").exists())
        self.assertFalse((self.project / ".coverage").exists())

    def test_unlisted_file_fails(self):
        (self.project / "reversi" / "test" / "MysteryTest.py").write_text("")
        result = self.invoke("ReversiPointTest")
        self.assertEqual(result.returncode, 1)
        self.assertIn("unlisted", result.stdout)

    def test_unknown_name_returns_two(self):
        result = self.invoke("UnknownTest")
        self.assertEqual(result.returncode, 2)

    def test_success_returns_zero(self):
        (self.project / "reversi" / "test" / "ReversiPointTest.py").write_text(
            "print('TEST CASE1 OK'); print('TEST CASE2 OK')")
        result = self.invoke("ReversiPointTest")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ok ReversiPointTest (2 cases)", result.stdout)


if __name__ == "__main__":
    unittest.main()
