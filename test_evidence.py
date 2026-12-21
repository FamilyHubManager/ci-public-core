import unittest
from evidence import classify


class EvidenceTests(unittest.TestCase):
    def test_states(self):
        sha = "a"*40
        job = dict(head_sha=sha, labels=["self-hosted"], status="completed", conclusion="success")
        self.assertEqual(classify(sha, [job]), "passed")
        self.assertEqual(classify("b"*40, [job]), "missing")
        for value, result in (("skipped", "missing"), ("cancelled", "failed"), (None, "failed")):
            self.assertEqual(classify(sha, [dict(job, conclusion=value)]), result)
        self.assertEqual(classify(sha, [job, dict(job, status="queued", conclusion=None)]), "queued")
        self.assertEqual(classify(sha, [job], public=True), "review-route")
        hosted = dict(job, labels=["ubuntu-latest"])
        self.assertEqual(classify(sha, [hosted]), "review-route")
        self.assertEqual(classify(sha, [hosted], public=True), "passed")
        self.assertEqual(classify(sha, [dict(hosted, labels=["large"])], public=True), "review-route")
