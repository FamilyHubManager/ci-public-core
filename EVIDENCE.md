# Classify job results

Use Python 3.10 or later. Run `python3 -m unittest test_evidence` from the repository root.

```python
from evidence import classify

revision = "a" * 40
jobs = [{"head_sha": revision, "labels": ["ubuntu-latest"],
         "status": "completed", "conclusion": "success"}]
assert classify(revision, jobs, public=True) == "passed"
```

Supply one complete run attempt from a trusted source. Fetch every page, verify the expected repository and workflow, and compare the required job names before interpreting the result. Skipped jobs and other revisions do not count toward the sample. Empty samples return `missing`.

The classifier makes no network requests and only summarizes the supplied records. It cannot verify pricing, authenticate a runner, or authorize a merge. Check repository visibility and billing eligibility separately.
