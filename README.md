# Public Node validation

This toolkit runs manually or as a reusable GitHub Actions workflow on standard Ubuntu hosted runners. Its first reviewed upstream is [Ghostfolio](https://github.com/ghostfolio/ghostfolio), pinned at [ae9588b1ac94e1f12126259f34cd452b158bb909](https://github.com/ghostfolio/ghostfolio/commit/ae9588b1ac94e1f12126259f34cd452b158bb909).

Run **Validate public Node project** from the Actions tab with its default inputs. Reusable callers can reference `.github/workflows/validate.yml` at a full reviewed toolkit revision, specifying the same repository and commit. Both the caller and upstream must be public GitHub repositories.

Both jobs require event metadata explicitly identifying a public, non-private repository before a runner is allocated. The policy job verifies the exact repository and commit allowlist, anonymous repository visibility, canonical upstream identity and main-branch ancestry before any source is fetched. Four independent jobs fetch the exact commit and install its locked dependencies. Their checks are lint, full-tree format, tests and a production build, which includes Storybook for the initial upstream.

The workflow uses no repository credentials, cache, artifact publication, deployment or write permissions. Source is fetched anonymously. Keep reusable callers free of inherited secrets and run the toolkit only on the ordinary public Ubuntu hosted runner.

To add another upstream, review its public source and lockfile, select a full commit on its public upstream main, record the supported Node version in the allowlist and confirm the project scripts used by the four validation jobs are compatible. Adapt the fixed commands explicitly if needed. Do not accept arbitrary repositories, branches or shell commands at dispatch time.

Local policy tests (Python 3 and PyYAML) and workflow lint:

```sh
python -m unittest discover -s tests
actionlint .github/workflows/validate.yml
```

These checks do not install upstream dependencies or perform the upstream build.
