import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("check_api_docs.py")
spec = importlib.util.spec_from_file_location("check_api_docs", SCRIPT)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class CheckApiDocsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.html = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write_page(self, owner, targets):
        areas = "".join(f'<area href="{checker.page(target)}" />' for target in targets)
        (self.html / checker.page(owner)).write_text(
            f'<map name="{owner}_coll__map" id="{owner}_coll__map">{areas}</map>',
            encoding="utf-8",
        )

    def write_complete_pages(self, missing_target=None, without_map=False):
        for owner, targets in checker.RELATIONS.items():
            links = sorted(targets)
            if owner == "ReversiPlay" and missing_target in links:
                links.remove(missing_target)
            content = "" if without_map and owner == "ReversiPlay" else None
            if content is None:
                self.write_page(owner, links)
            else:
                (self.html / checker.page(owner)).write_text(content, encoding="utf-8")

    def test_all_relationship_lines_present(self):
        self.write_complete_pages()
        self.assertEqual(checker.missing_relations(self.html), [])

    def test_missing_line_names_relationship(self):
        self.write_complete_pages(missing_target="Reversi")
        self.assertEqual(checker.missing_relations(self.html), ["ReversiPlay -> Reversi"])

    def test_missing_map_returns_all_relationships_for_class(self):
        self.write_complete_pages(without_map=True)
        self.assertEqual(checker.missing_relations(self.html), [
            "ReversiPlay -> Reversi",
            "ReversiPlay -> ReversiSetting",
        ])


if __name__ == "__main__":
    unittest.main()
