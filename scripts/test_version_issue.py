import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("version-issue.sh")


class VersionIssueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.log = self.root / "log"
        self.issue_file = self.root / "issues.json"
        self.issue_file.write_text("[]")
        self.body = self.root / "body.md"
        self.body.write_text("needs update\n")
        gh = self.bin / "gh"
        gh.write_text('''#!/usr/bin/env python3
import json, os, sys
args=sys.argv[1:]
with open(os.environ["GH_LOG"], "a") as f: f.write(json.dumps(args) + "\\n")
if args[:3] == ["issue", "list", "--state"]:
 if os.environ.get("GH_FAIL"): sys.exit(9)
 print(open(os.environ["ISSUES"]).read())
elif args[:2] == ["issue", "create"]: print("created")
elif args[:2] in (["issue", "edit"], ["issue", "comment"], ["issue", "close"]): pass
else: sys.exit(8)
''')
        gh.chmod(0o755)
        self.env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}", "GH_LOG": str(self.log), "ISSUES": str(self.issue_file)}

    def tearDown(self):
        self.temp.cleanup()

    def invoke(self, *args):
        return subprocess.run(["bash", str(SCRIPT), str(self.body), *args], env=self.env, capture_output=True, text=True)

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.exists() else []

    def set_issue(self, author="app/github-actions", body="old\n", title="Python / Django の更新確認"):
        self.issue_file.write_text(json.dumps([{"number": 42, "title": title, "author": {"login": author}, "body": body}]))

    def test_create_update_close_and_noop(self):
        result = self.invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls()[-1][:2], ["issue", "create"])
        self.set_issue()
        self.invoke()
        self.assertEqual(self.calls()[-1][:2], ["issue", "edit"])
        self.body.write_text("")
        self.invoke()
        self.assertEqual([c[:2] for c in self.calls()][-2:], [["issue", "comment"], ["issue", "close"]])
        self.log.unlink()
        self.issue_file.write_text("[]")
        self.invoke()
        self.assertEqual(len(self.calls()), 1)

    def test_ignores_other_authors_same_title(self):
        self.set_issue("someone-else")
        self.assertEqual(self.invoke().returncode, 0)
        self.assertEqual(self.calls()[-1][:2], ["issue", "create"])

    def test_list_failure_propagates(self):
        self.env["GH_FAIL"] = "1"
        self.assertNotEqual(self.invoke().returncode, 0)

    def test_custom_title_and_same_body(self):
        title = "画面の更新が止まっています"
        self.assertEqual(self.invoke(title).returncode, 0)
        self.assertEqual(self.calls()[-1], ["issue", "create", "--title", title, "--body-file", str(self.body)])
        self.set_issue(title=title, body="needs update")
        before = len(self.calls())
        self.assertEqual(self.invoke(title).returncode, 0)
        self.assertEqual(len(self.calls()), before + 1)
        self.assertFalse(any(call[:2] == ["issue", "edit"] for call in self.calls()[before:]))


if __name__ == "__main__":
    unittest.main()
