"""Classify actual job evidence for a revision without contacting any provider."""
import re


def classify(sha, jobs, *, public=False):
    if not re.fullmatch(r"[a-f0-9]{40}", sha):
        raise ValueError("Expected full commit ID")
    live = [j for j in jobs if j.get("head_sha") == sha and j.get("conclusion") != "skipped"]
    if not live:
        return "missing"
    states = set()
    for job in live:
        labels = {s.lower() for s in job.get("labels", [])}
        if public:
            if len(labels) != 1 or not labels <= {"ubuntu-latest", "windows-latest", "macos-latest"}:
                return "review-route"
        elif "self-hosted" not in labels:
            return "review-route"
        if job.get("status") == "completed":
            states.add("passed" if job.get("conclusion") == "success" else "failed")
        elif job.get("status") in {"queued", "in_progress", "waiting", "pending"}:
            states.add("running" if job["status"] == "in_progress" else "queued")
        else:
            states.add("unknown")
    return next(s for s in ("failed", "unknown", "running", "queued", "passed") if s in states)
