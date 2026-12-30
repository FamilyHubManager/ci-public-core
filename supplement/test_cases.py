import tempfile
from pathlib import Path
import unittest
from select_cases import cases


class Selection(unittest.TestCase):
    def test_partition_and_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root/'tests').mkdir()
            paths = ['tests/a.test.mjs', 'tests/z.test.mjs']
            for name in paths + ['tests/plugin.test.mjs']:
                (root/name).touch()
            self.assertEqual(cases(root, paths, 0) + cases(root, paths, 1), paths)
            for bad in [paths*2, ['tests/plugin.test.mjs'], ['tests/../out.test.mjs'], ['tests/b.test.mjs']]:
                with self.assertRaises(ValueError):
                    cases(root, bad, 0)
