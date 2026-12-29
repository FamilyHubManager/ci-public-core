from pathlib import Path
import tempfile
import unittest
from stage import stage


class Stage(unittest.TestCase):
    def test_only_declared_package_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            test = 'tests/fixture.test.mjs'
            module = 'node_modules/js-yaml/dist/js-yaml.mjs'
            for name in [test, module, 'node_modules/js-yaml/extra.mjs']:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text('fixture')
            out = root / 'cases'
            stage(root, {test: [test, module]}, 0, 1, out)
            self.assertEqual(len(list(out.rglob('*.mjs'))), 2)
            for name in ['node_modules/unlisted/a', 'tests/node_modules/js-yaml/a',
                         'node_modules/js-yaml/node_modules/x', 'plugin.mjs', '../parent']:
                with self.assertRaises(ValueError):
                    stage(root, {test: [test, name]}, 0, 1, out)
