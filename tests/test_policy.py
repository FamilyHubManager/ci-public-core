import os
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
