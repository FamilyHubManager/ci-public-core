import json
from pathlib import Path
import unittest
import yaml


class Checks(unittest.TestCase):
    def test_isolation(self):
        path = Path(__file__).resolve().parents[1] / '.github/workflows/checks.yml'
        text = path.read_text()
        cfg = yaml.safe_load(text)
        self.assertEqual(cfg['permissions'], {})
        self.assertEqual(cfg['jobs']['suite']['needs'], 'policy')
        for job in cfg['jobs'].values():
            self.assertEqual(job['runs-on'], 'ubuntu-latest')
            self.assertIn('repository.private == false', job['if'])
        for flag in ('--network none', '--cap-drop ALL', '--read-only', '0 1000 1990',
                     'target=/app,readonly', 'target=/checks,readonly', '/checks/native.mjs',
                     '--experimental-vm-modules', 'wait "$pid" || rc=1'):
            self.assertIn(flag, text)
        for word in ('secrets.', 'github.token', 'inputs.', 'upload-artifact', 'docker push'):
            self.assertNotIn(word, text)

    def test_pins(self):
        manifest = json.loads(Path(__file__).with_name('manifest.json').read_text())
        self.assertEqual(len(manifest), 35)
        for test, row in manifest.items():
            self.assertGreater(row['passed'], 0)
            self.assertIn(test, row['inputs'])
            self.assertIn('tests/helpers.mjs', row['inputs'])
            for name, digest in row['inputs'].items():
                self.assertNotIn('plugin', name.lower())
                self.assertRegex(digest, r'^[0-9a-f]{64}$')
