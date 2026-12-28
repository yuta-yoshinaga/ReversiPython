import os
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).with_name("shared-page.sh")
FILES = {
    "css": ["bootstrap.min.css", "theme/Cerulean/bootstrap.min.css"],
    "js": ["func.js", "ReversiSetting.js"],
    "images": ["apple-touch-icon.png", "favicon.ico"],
    "fonts": ["glyphicons-halflings-regular.woff2"],
}
CSS = ["bootstrap.min.css", "bootstrap-theme.min.css", "jquery.minicolors.css", "style.css"]
JS = ["jquery-3.8.0.min.js", "jQuery.stringify.js", "bootstrap.min.js",
      "jquery.minicolors.min.js", "ReversiSetting.js", "markup.js", "func.js"]


def source_index(css=None, js=None, startup=True):
    css = CSS if css is None else css
    js = JS if js is None else js
    lines = [f'<link href="./css/{name}" rel="stylesheet">' for name in css]
    lines += [f'<script src="./js/{name}"></script>' for name in js]
    if startup:
        lines += ["        Reversi.start('#reversi');"]
    return ("\n".join(lines) + "\n").encode()


def template(css=None, js=None):
    css = CSS if css is None else css
    js = JS if js is None else js
    lines = ['{% load static %}']
    lines += [f'<link href="{{% static "reversi/css/{name}" %}}">' for name in css]
    lines += [f'<script src="{{% static "reversi/js/{name}" %}}"></script>' for name in js]
    return ("\n".join(lines) + "\n").encode()


class SharedPageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)
        self.root = base / "repo"
        self.source = base / "source"
        (self.root / "scripts").mkdir(parents=True)
        (self.root / "static/reversi").mkdir(parents=True)
        (self.root / "templates/reversi").mkdir(parents=True)
        public = self.source / "public"
        for directory, names in FILES.items():
            for name in names:
                path = public / directory / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"source " + name.encode())
        (public / "css/theme/Cerulean").mkdir(parents=True, exist_ok=True)
        (public / "css/theme/Cerulean/bootstrap.min.css").write_bytes(b"theme")
        (public / "fonts/glyphicons-halflings-regular.woff2").write_bytes(b"font")
        (public / "index.html").write_bytes(source_index())
        (public / "manifest.json").write_text("{}")
        (self.root / "templates/reversi/index.html").write_bytes(template())
        self.env = {**os.environ, "SHARED_PAGE_ROOT": str(self.root),
                    "SHARED_PAGE_SOURCE": str(self.source)}

    def tearDown(self):
        self.temp.cleanup()

    def invoke(self, *args):
        return subprocess.run(["bash", str(SCRIPT), *args], env=self.env,
                              capture_output=True, text=True)

    def sync(self):
        result = self.invoke("sync", "v1.7.0")
        self.assertEqual(result.returncode, 0, result.stderr)

    def snapshot(self):
        return {str(path.relative_to(self.root)): path.read_bytes()
                for path in self.root.rglob("*") if path.is_file()}

    def assert_drift(self, *expected):
        result = self.invoke("check")
        self.assertEqual(result.returncode, 1, result.stderr)
        for text in expected:
            self.assertIn(text, result.stderr.replace("'", ""))

    def test_sync_copies_four_directories_and_theme_fonts_then_check(self):
        self.sync()
        target = self.root / "static/reversi"
        self.assertEqual((target / "css/bootstrap.min.css").read_bytes(), b"source bootstrap.min.css")
        self.assertFalse((target / "css/css").exists())
        self.assertEqual((target / "css/theme/fonts/glyphicons-halflings-regular.woff2").read_bytes(), b"font")
        self.assertEqual((target / "fonts/glyphicons-halflings-regular.woff2").read_bytes(), b"font")
        self.assertFalse((target / "manifest.json").exists())
        self.assertEqual((self.root / "scripts/shared-page.version").read_text(), "v1.7.0\n")
        self.assertEqual(self.invoke("check").returncode, 0)

    def test_check_reports_all_expected_and_actual_tree_drift(self):
        self.sync()
        target = self.root / "static/reversi"
        (target / "js/func.js").write_bytes(b"changed")
        (target / "css/theme/fonts/glyphicons-halflings-regular.woff2").unlink()
        self.assert_drift("actual/js/func.js differ", "Only in expected/css/theme/fonts")

    def test_missing_or_changed_theme_font_is_detected(self):
        self.sync()
        target = self.root / "static/reversi/css/theme/fonts/glyphicons-halflings-regular.woff2"
        target.write_bytes(b"changed")
        self.assert_drift("actual/css/theme/fonts/glyphicons-halflings-regular.woff2 differ")

    def test_existing_theme_fonts_in_source_fails_before_changes(self):
        path = self.source / "public/css/theme/fonts/existing.woff"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"duplicate")
        before = self.snapshot()
        for args in (("sync", "v1.7.0"), ("check",)):
            result = self.invoke(*args)
            self.assertEqual(result.returncode, 1)
            self.assertIn("css/theme/fonts", result.stderr)
            self.assertEqual(self.snapshot(), before)

    def test_unknown_and_hidden_source_entries_fail_both_commands_untouched(self):
        for name in ("unexpected.txt", ".hidden"):
            with self.subTest(name=name):
                (self.source / "public" / name).write_text("bad")
                before = self.snapshot()
                for args in (("sync", "v2.0.0"), ("check",)):
                    result = self.invoke(*args)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(name, result.stderr)
                    self.assertEqual(self.snapshot(), before)
                (self.source / "public" / name).unlink()

    def test_manifest_is_allowed_but_not_copied(self):
        self.sync()
        self.assertFalse((self.root / "static/reversi/manifest.json").exists())

    def test_source_startup_must_appear_once_and_sync_is_atomic(self):
        self.sync()
        before = self.snapshot()
        for index in (b"", source_index(startup=False), source_index() + source_index().splitlines()[-1] + b"\n"):
            (self.source / "public/index.html").write_bytes(index)
            result = self.invoke("sync", "v2.0.0")
            self.assertEqual(result.returncode, 1)
            self.assertEqual(self.snapshot(), before)

    def test_source_and_template_paths_must_match_order_exactly(self):
        self.sync()
        page = self.root / "templates/reversi/index.html"
        for kind, content in (("css", template(css=CSS[::-1])),
                              ("css", template(css=CSS + ["extra.css"])),
                              ("js", template(js=JS[:-1]))):
            with self.subTest(content=content):
                page.write_bytes(content)
                self.assert_drift(f"{kind} paths differ")
        page.write_bytes(template())
        self.assertEqual(self.invoke("check").returncode, 0)

    def test_extra_file_is_detected_and_removed_by_sync(self):
        self.sync()
        extra = self.root / "static/reversi/js/old name.js"
        extra.write_bytes(b"")
        self.assert_drift("Only in actual/js: old name.js")
        self.sync()
        self.assertFalse(extra.exists())

    def test_sync_updates_assets_and_version_before_reporting_template_mismatch(self):
        (self.root / "templates/reversi/index.html").write_bytes(template(js=JS[:-1]))
        result = self.invoke("sync", "v1.7.0")
        self.assertEqual(result.returncode, 1)
        self.assertIn("template", result.stderr.lower())
        self.assertTrue((self.root / "static/reversi/js/func.js").exists())
        self.assertEqual((self.root / "scripts/shared-page.version").read_text(), "v1.7.0\n")

    def test_invalid_tag_fails(self):
        result = self.invoke("sync", "v1.7")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "scripts/shared-page.version").exists())


if __name__ == "__main__":
    unittest.main()
