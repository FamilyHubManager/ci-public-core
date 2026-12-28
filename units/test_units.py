import json
from pathlib import Path
import tempfile
import unittest
import yaml
from stage import stage


class Units(unittest.TestCase):
    def test_policy(self):
        path = Path(__file__).resolve().parents[1] / '.github/workflows/units.yml'
        text = path.read_text()
        cfg = yaml.safe_load(text)
        self.assertEqual(cfg['permissions'], {})
        self.assertEqual(cfg['jobs']['suite']['needs'], 'policy')
        for job in cfg['jobs'].values():
            self.assertEqual(job['runs-on'], 'ubuntu-latest')
            self.assertIn('repository.private == false', job['if'])
            self.assertIn("repository.visibility == 'public'", job['if'])
        for flag in ('--network none', '--read-only', '--cap-drop ALL', 'target=/app,readonly',
                     'pass 258', 'skipped 0', 'fail 0', '0 1000 1990'):
            self.assertIn(flag, text)
        for word in ('secrets.', 'github.token', 'inputs.', 'upload-artifact', 'docker push'):
            self.assertNotIn(word, text)

    def test_reject_wrong_input(self):
        manifest = json.loads(Path(__file__).with_name('manifest.json').read_text())
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / next(iter(manifest))
            source.parent.mkdir()
            source.write_text('changed')
            with self.assertRaisesRegex(ValueError, 'Source mismatch'):
                stage(Path(root), Path(root) / 'out', manifest)
