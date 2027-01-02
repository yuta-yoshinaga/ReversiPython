#!/usr/bin/env python3
"""Run the legacy Reversi test modules and validate their printed results."""
import argparse
import concurrent.futures
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import NamedTuple

EXPECTED = {
    "ReversiPointTest": 2,
    "ReversiHistoryTest": 3,
    "ReversiSettingTest": 17,
    "ReversiPlayTest": 22,
    "ReversiTest": 41,
    "ReversiSearchTest": 6,
}
TIMEOUT = 60
ROOT = Path(__file__).resolve().parent.parent
TEST_DIR = ROOT / "reversi" / "test"


class ModuleResult(NamedTuple):
    module: str
    returncode: int
    stdout: str
    stderr: str
    reason: str
    ng_lines: list
    ok_count: int


def run_module(module, cache_dir, timeout=TIMEOUT, coverage=False):
    cache_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPYCACHEPREFIX"] = str(cache_dir)
    if coverage:
        env["COVERAGE_FILE"] = str(cache_dir.parent / ".coverage")
    command = [sys.executable, "-m", "test." + module]
    if coverage:
        command = [sys.executable, "-m", "coverage", "run", "--parallel-mode", "--source=model"] + command[1:]
    try:
        result = subprocess.run(command, cwd=str(ROOT / "reversi"), env=env,
                                text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout or ""
        err = exc.stderr or ""
        if isinstance(out, bytes):
            out = out.decode(errors="replace")
        if isinstance(err, bytes):
            err = err.decode(errors="replace")
        return ModuleResult(module, 124, out, err, "timed out after {} seconds".format(timeout), [], 0)
    output = result.stdout
    lines = output.splitlines()
    case_pattern = re.compile(r"^TEST CASE\d+ (OK|NG)\b")
    ng_lines = [line for line in lines if (match := case_pattern.match(line)) and match.group(1) == "NG"]
    ok_count = sum(1 for line in lines if (match := case_pattern.match(line)) and match.group(1) == "OK")
    reasons = []
    if result.returncode:
        reasons.append("exit status {}".format(result.returncode))
    if ng_lines:
        reasons.append("NG output")
    if ok_count != EXPECTED[module]:
        reasons.append("expected {} OK cases, got {}".format(EXPECTED[module], ok_count))
    return ModuleResult(module, result.returncode, output, result.stderr,
                        "; ".join(reasons), ng_lines, ok_count)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--coverage", action="store_true")
    parser.add_argument("--json", dest="json_path")
    parser.add_argument("--timeout", type=float, default=TIMEOUT, help=argparse.SUPPRESS)
    parser.add_argument("modules", nargs="*")
    args = parser.parse_args(argv)
    unknown = sorted(set(args.modules) - set(EXPECTED))
    if unknown:
        print("unknown module: {}".format(", ".join(unknown)), file=sys.stderr)
        return 2
    actual = {p.stem for p in TEST_DIR.glob("*Test.py")}
    extra = sorted(actual - set(EXPECTED))
    if extra:
        print("FAIL test inventory: unlisted test module(s): {}".format(", ".join(extra)))
        return 1
    modules = args.modules or list(EXPECTED)
    if args.coverage:
        try:
            import coverage  # noqa: F401
        except ImportError:
            print("coverage is required; install it with: python3 -m pip install -r requirements-dev.txt", file=sys.stderr)
            return 2
    with tempfile.TemporaryDirectory(prefix="reversi-test-") as temp:
        temp_path = Path(temp)
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(modules)) as pool:
            futures = [pool.submit(run_module, name, temp_path / "pycache", args.timeout, args.coverage)
                       for name in modules]
            results = [future.result() for future in futures]
        coverage_test = None
        if args.coverage and (ROOT / "reversi" / "test_interactor.py").is_file():
            env = os.environ.copy()
            env["COVERAGE_FILE"] = str(temp_path / ".coverage")
            command = [sys.executable, "-m", "coverage", "run", "--parallel-mode",
                       "--source=reversi.model,reversi.usecase,reversi.adapter", "-m", "unittest",
                       "reversi.test_interactor", "reversi.test_json_presenter", "reversi.test_layers"]
            coverage_test = subprocess.run(command, cwd=str(ROOT), env=env, text=True,
                                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        failed = False
        if coverage_test is not None and coverage_test.returncode:
            failed = True
            print("FAIL layer unit tests under coverage")
            print(coverage_test.stdout.rstrip())
            print(coverage_test.stderr.rstrip())
        for result in results:
            module, rc, stdout, stderr, reason, ng_lines, count = result
            if reason:
                failed = True
                print("FAIL {}: {}".format(module, reason))
                for line in ng_lines:
                    print(line)
                if stderr:
                    print("\n".join(stderr.rstrip().splitlines()[-10:]))
            else:
                print("ok {} ({} cases)".format(module, count))
        if args.coverage:
            try:
                subprocess.run([sys.executable, "-m", "coverage", "combine", "--data-file", str(temp_path / ".coverage")],
                               cwd=str(ROOT), check=True)
                report = subprocess.run([sys.executable, "-m", "coverage", "report", "--data-file", str(temp_path / ".coverage")],
                                        cwd=str(ROOT), check=False)
                if report.returncode:
                    failed = True
                if args.json_path:
                    json_args = [sys.executable, "-m", "coverage", "json", "--data-file", str(temp_path / ".coverage")]
                    json_args += ["-o", str(Path(args.json_path).resolve())]
                    if subprocess.run(json_args, cwd=str(ROOT), check=False).returncode:
                        failed = True
            except (OSError, subprocess.CalledProcessError) as exc:
                print("FAIL coverage: {}".format(exc))
                failed = True
        return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
