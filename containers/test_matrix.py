from pathlib import Path
import unittest
import yaml

root = Path(__file__).resolve().parents[1]


class Matrix(unittest.TestCase):
    def test_public_inputs(self):
        text = (root / '.github/workflows/containers.yml').read_text()
        cfg = yaml.safe_load(text)
        self.assertEqual(cfg['permissions'], {})
        for event in ('pull_request', 'push'):
            self.assertIn('career-ops/package-lock.json', cfg[True][event]['paths'])
        for job in cfg['jobs'].values():
            self.assertEqual(job['runs-on'], 'ubuntu-latest')
            self.assertIn('repository.private == false', job['if'])
            self.assertIn("repository.visibility == 'public'", job['if'])
        self.assertEqual(cfg['jobs']['suite']['needs'], 'policy')
        matrix = cfg['jobs']['suite']['strategy']['matrix']
        self.assertEqual(matrix['shard'], [2, 3, 5, 6, 7, 8])
        self.assertEqual(matrix['identity'], ['all'])
        users = ['0', '1000', '1990']
        self.assertEqual(matrix['include'], [
            dict(shard=n, identity=u) for n in (1, 4) for u in users
        ])
        pairs = [(n, u) for n in matrix['shard'] for u in users]
        pairs.extend((row['shard'], row['identity']) for row in matrix['include'])
        self.assertCountEqual(pairs, [(n, u) for n in range(1, 9) for u in users])
        self.assertEqual(text.count('22a615dd3907d924bbb2995dbe76f64056a73f2e'), 2)
        self.assertIn('a50003e49c835c217508ebf36693bdbb1e224f0b', text)
        script = (root / 'containers/run.sh').read_text()
        for word in ('secrets.', 'github.token', 'inputs.', 'upload-artifact', 'docker push', '--privileged', '--volume'):
            self.assertNotIn(word, text + script)
        self.assertIn('[14]/0|[14]/1000|[14]/1990)', script)
        self.assertIn('[235678]/all)', script)
        self.assertIn('users=(0 1000 1990)', script)
        self.assertIn('wait "$pid" || rc=1', script)
        self.assertIn('--shard "$1/8"', script)
        image = (root / 'containers/Dockerfile').read_text()
        self.assertRegex(image, r'^FROM node:24-bookworm@sha256:[a-f0-9]{64}\n')
        self.assertIn('npm ci --ignore-scripts', image)
        self.assertIn('google-chrome-stable_159.0.8154.112-1_amd64.deb', image)
        self.assertIn('41145cd1d7b45a1e6138cb5dd57af3ceadd500693c011638c9befc8be8cede84', image)
        self.assertLess(image.index('sha256sum -c -'), image.index('apt-get install'))
        self.assertIn('--build-arg "SHARD=$1"', script)
