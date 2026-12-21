import os
import re
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import yaml


WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/validate.yml"
SOURCE = "ghostfolio/ghostfolio"
SHA = "ae9588b1ac94e1f12126259f34cd452b158bb909"
CALLER = "example-org/public-validation"


class PolicyTests(unittest.TestCase):
    def setUp(self):
        workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
        self.jobs = workflow["jobs"]
        run = self.jobs["policy"]["steps"][0]["run"]
        code = run.split("python3 - <<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
        self.policy = {"__name__": "policy"}
        exec(compile(code, str(WORKFLOW), "exec"), self.policy)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.output = Path(temporary.name) / "output"
        self.environment = {
            "REQUESTED_REPOSITORY": SOURCE,
            "REQUESTED_COMMIT": SHA,
            "CALLER_PRIVATE": "false",
            "CALLER_VISIBILITY": "public",
            "GITHUB_SERVER_URL": "https://github.com",
            "GITHUB_REPOSITORY": CALLER,
            "GITHUB_OUTPUT": str(self.output),
        }
        self.responses = {
            f"repos/{CALLER}": self.public(CALLER),
            f"repos/{SOURCE}": self.public(SOURCE),
            f"repos/{SOURCE}/compare/{SHA}...main": {
                "status": "ahead",
                "behind_by": 0,
                "merge_base_commit": {"sha": SHA},
            },
        }

    @staticmethod
    def public(name):
        return {"full_name": name, "visibility": "public", "private": False,
                "default_branch": "main"}

    def verify(self, **overrides):
        with patch.dict(os.environ, self.environment | overrides, clear=True):
            with patch.dict(self.policy, {"api": self.responses.__getitem__}):
                self.policy["verify"]()

    def rejected(self, **overrides):
        with self.assertRaises((ValueError, KeyError)):
            self.verify(**overrides)
        self.assertFalse(self.output.exists())

    def test_exact_public_pin(self):
        self.verify()
        self.assertEqual(self.output.read_text().splitlines(), [
            f"repository={SOURCE}", f"commit={SHA}", "node_version=22.23.2"
        ])

    def test_reject_unreviewed_repository_and_pin(self):
        for repository in ("example-org/private-repo", "example-org/public-fork",
                           "https://github.com/ghostfolio/ghostfolio", SOURCE + "\n"):
            with self.subTest(repository=repository):
                self.rejected(REQUESTED_REPOSITORY=repository)
        for commit in ("main", SHA[:9], "1" * 40, SHA + "\n"):
            with self.subTest(commit=commit):
                self.rejected(REQUESTED_COMMIT=commit)

    def test_reject_private_caller(self):
        self.rejected(CALLER_PRIVATE="true")

    def test_reject_unknown_visibility(self):
        self.rejected(CALLER_PRIVATE="")
        self.rejected(CALLER_PRIVATE="null")
        self.rejected(CALLER_VISIBILITY="")
        self.rejected(CALLER_VISIBILITY="internal")
        self.rejected(CALLER_VISIBILITY="private")

    def test_reject_enterprise_server(self):
        self.rejected(GITHUB_SERVER_URL="https://github.example.com")

    def test_live_visibility_must_be_public(self):
        for repository in (CALLER, SOURCE):
            with self.subTest(repository=repository):
                self.responses[f"repos/{repository}"]["visibility"] = "private"
                self.rejected()
                self.responses[f"repos/{repository}"]["visibility"] = "public"

    def test_reject_moved_repository(self):
        self.responses[f"repos/{SOURCE}"]["full_name"] = "example-org/moved"
        self.rejected()

    def test_reject_non_ancestor(self):
        compare = self.responses[f"repos/{SOURCE}/compare/{SHA}...main"]
        compare["status"] = "diverged"
        compare["behind_by"] = 1
        self.rejected()

    def test_preallocation_visibility_guards(self):
        expected = ("${{ toJSON(github.event.repository.private) == 'false' "
                    "&& github.event.repository.visibility == 'public' }}")
        for job in self.jobs.values():
            self.assertEqual(job["if"], expected)

    def test_reviewed_format_preparation_applies_to_every_check(self):
        steps = self.jobs["validate"]["steps"]
        names = [step["name"] for step in steps]
        preparation = names.index("Prepare reviewed upstream formatting baseline")
        self.assertLess(names.index("Install locked dependencies"), preparation)
        self.assertLess(preparation, names.index("Run validation"))
        self.assertNotIn("matrix", steps[preparation]["if"])
        self.assertIn(SHA, steps[preparation]["if"])
        self.assertIn("npm run format:check -- --all", steps[-1]["run"])

        script = steps[preparation]["run"]
        entries = re.findall(r"'([^']+\.ts)': \[\s*'([a-f0-9]{64})',\s*'([a-f0-9]{64})'",
                             script)
        self.assertEqual(len(entries), 6)
        self.assertEqual(len({entry[0] for entry in entries}), 6)
        self.assertTrue(all(original != formatted
                            for _, original, formatted in entries))
        self.assertIn("'--debug-check', '--write'", script)
        self.assertIn("assert.deepEqual(syntax", script)

    def test_format_preparation_rejects_tampered_bytes_before_formatting(self):
        step = next(step for step in self.jobs["validate"]["steps"]
                    if step["name"] == "Prepare reviewed upstream formatting baseline")
        script = step["run"].split("node <<'JS'\n", 1)[1].rsplit("\nJS", 1)[0]
        first_path = re.search(r"'([^']+\.ts)':", script).group(1)
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / first_path
            source.parent.mkdir(parents=True)
            source.write_bytes(b"synthetic tampered file")
            result = subprocess.run(["node"], input=script, text=True, cwd=temporary,
                                    capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Unexpected input bytes", result.stderr)
            self.assertEqual(source.read_bytes(), b"synthetic tampered file")

    def test_standard_runner_and_independent_checks(self):
        for job in self.jobs.values():
            self.assertEqual(job["runs-on"], "ubuntu-latest")
        validate = self.jobs["validate"]
        self.assertEqual(validate["needs"], "policy")
        self.assertFalse(validate["strategy"]["fail-fast"])
        self.assertEqual(set(validate["strategy"]["matrix"]["check"]),
                         {"lint", "format", "test", "production"})


if __name__ == "__main__":
    unittest.main()
