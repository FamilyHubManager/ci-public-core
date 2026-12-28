from pathlib import Path
import unittest
import yaml


class Partition(unittest.TestCase):
    def test_complete_partition_with_both_matrices_active(self):
        workflows = Path(__file__).resolve().parents[1] / '.github/workflows'
        inventory = yaml.safe_load((workflows / 'inventory.yml').read_text())
        containers = yaml.safe_load((workflows / 'containers.yml').read_text())
        suite = inventory['jobs']['suite']
        parts = suite['strategy']['matrix']['shard']
        self.assertEqual(parts, list(range(len(parts))))
        self.assertGreater(len(parts), 0)
        step = suite['steps'][-1]
        self.assertEqual(step['env']['PARTS'], '${{ strategy.job-total }}')
        self.assertEqual(step['env']['PART'], '${{ matrix.shard }}')
        self.assertIn('release-observer "$PART" "$PARTS"', step['run'])
        matrix = containers['jobs']['suite']['strategy']['matrix']
        jobs = len(matrix['shard']) * len(matrix['identity']) + len(matrix['include'])
        self.assertLessEqual(len(parts) + jobs, 20)
