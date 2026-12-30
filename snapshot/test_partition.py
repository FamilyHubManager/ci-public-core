from pathlib import Path
import tempfile
import unittest
from partition import partition


class Snapshot(unittest.TestCase):
    def test_complement_is_complete_and_disjoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / 'tests').mkdir()
            for name in ['a','b','c','plugin','find-installed-package']:
                (root / 'tests' / (name+'.test.mjs')).touch()
            plan = {'tests/a.test.mjs', 'tests/find-installed-package.test.mjs'}
            rows = partition(root, plan, 0, 2) + partition(root, plan, 1, 2)
            self.assertEqual(sorted(rows), ['tests/b.test.mjs','tests/c.test.mjs','tests/find-installed-package.test.mjs'])
            with self.assertRaises(ValueError):
                partition(root, plan, -1, 2)
