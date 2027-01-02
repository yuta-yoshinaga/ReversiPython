"""Tests for the dependency direction between application layers."""

import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).parent


def forbidden_imports(path, source=None):
    """Return imports that cross upward from the given layer's source."""
    tree = ast.parse(path.read_text() if source is None else source)
    layer = path.parent.name
    package = '.'.join(path.relative_to(ROOT.parent).parts[:-1])
    allowed_local = {
        'model': ('reversi.model',),
        'usecase': ('reversi.model', 'reversi.usecase'),
        'adapter': ('reversi.model', 'reversi.usecase', 'reversi.adapter'),
    }[layer]
    forbidden = {'django', 'http', 'urllib', 'reversiPython'} | (set() if layer == 'adapter' else {'json'})
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ''
            if node.level:
                parts = package.split('.')[:len(package.split('.')) - node.level + 1]
                base = '.'.join(parts + ([base] if base else []))
            imported = [base] if base else []
            if base == 'reversi':
                imported.extend(f'reversi.{alias.name}' for alias in node.names)
        else:
            continue
        for name in imported:
            if name.split('.')[0] in forbidden:
                found.append(name)
            elif name == 'reversi' or name.startswith('reversi.'):
                if not any(name == prefix or name.startswith(prefix + '.') for prefix in allowed_local):
                    found.append(name)
    return found


class LayerTests(unittest.TestCase):
    """Check layer files and prohibited import directions."""

    def test_layer_directories_have_python_files_and_imports_point_down(self):
        """Require source files and scan all imports in the three layers."""
        for name in ('model', 'usecase', 'adapter'):
            folder = ROOT / name
            files = list(folder.glob('*.py'))
            self.assertTrue(files, name)
            for path in files:
                with self.subTest(path=path):
                    self.assertEqual(forbidden_imports(path), [])

    def test_detects_an_upward_import_in_every_layer(self):
        """Find a prohibited dependency supplied as source text."""
        for folder, source, expected in (
                ('model', 'from reversi.usecase import interactor', 'reversi.usecase'),
                ('model', 'from ..views import frontController', 'reversi.views'),
                ('usecase', 'from ..adapter.json_presenter import JsonPresenter', 'reversi.adapter.json_presenter'),
                ('adapter', 'from .. import views', 'reversi.views'),
                ('adapter', 'import django.http', 'django.http'),
                ('model', 'import json', 'json'),
                ('usecase', 'import http.cookies', 'http.cookies'),
                ('usecase', 'from reversiPython import settings', 'reversiPython'),
                ('adapter', 'from urllib import parse', 'urllib')):
            with self.subTest(source=source):
                self.assertIn(expected, forbidden_imports(ROOT / folder / 'x.py', source))


if __name__ == '__main__':
    unittest.main()
