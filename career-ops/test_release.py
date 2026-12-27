"""Offline checks for the public release matrix."""
import json
from pathlib import Path
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/career-ops.yml"


class ReleaseTests(unittest.TestCase):
    def test_only_public_hosts_and_immutable_inputs(self):
        text = WORKFLOW.read_text(encoding="utf-8")
        config = yaml.safe_load(text)
        self.assertEqual(config["permissions"], {})
        self.assertNotIn("secrets.", text)
        self.assertNotIn("github.token", text)
        self.assertNotIn("workflow_call", text)
        self.assertNotIn("inputs.", text)
        self.assertNotIn("upload-artifact", text)
        for job in config["jobs"].values():
            self.assertEqual(job["runs-on"], "ubuntu-latest")
            self.assertIn("repository.private == false", job["if"])
            self.assertIn("repository.visibility == 'public'", job["if"])
        suite = config["jobs"]["suite"]
        self.assertEqual(suite["needs"], "policy")
        self.assertEqual(suite["strategy"]["matrix"]["shard"], list(range(1, 9)))
        self.assertEqual(text.count("22a615dd3907d924bbb2995dbe76f64056a73f2e"), 2)
        self.assertIn("a50003e49c835c217508ebf36693bdbb1e224f0b", text)
        self.assertIn("npm ci --ignore-scripts", text)

    def test_dependencies(self):
        packages = json.loads((ROOT / "career-ops/package-lock.json").read_text())["packages"]
        self.assertEqual(packages[""]["version"], "1.41.0")
        for key, package in packages.items():
            if key:
                self.assertTrue(package["resolved"].startswith("https://registry.npmjs.org/"))
                self.assertTrue(package["integrity"].startswith("sha512-"))


if __name__ == "__main__":
    unittest.main()
