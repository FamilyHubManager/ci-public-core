# Public Node validation

This toolkit runs manually or as a reusable GitHub Actions workflow on standard Ubuntu hosted runners. Its first reviewed upstream is [Ghostfolio](https://github.com/ghostfolio/ghostfolio), pinned at [ae9588b1ac94e1f12126259f34cd452b158bb909](https://github.com/ghostfolio/ghostfolio/commit/ae9588b1ac94e1f12126259f34cd452b158bb909).

Run **Validate public Node project** from the Actions tab with its default inputs. Reusable callers can reference `.github/workflows/validate.yml` at a full reviewed toolkit revision, specifying the same repository and commit. Both the caller and upstream must be public GitHub repositories.

Both jobs require event metadata explicitly identifying a public, non-private repository before a runner is allocated. The policy job verifies the exact repository and commit allowlist, anonymous repository visibility, canonical upstream identity and main-branch ancestry before any source is fetched. Four independent jobs fetch the exact commit and install its locked dependencies. Their checks are lint, full-tree format, tests and a production build, which includes Storybook for the initial upstream.

The workflow uses no repository credentials, cache, artifact publication, deployment or write permissions. Source is fetched anonymously. Keep reusable callers free of inherited secrets and run the toolkit only on the ordinary public Ubuntu hosted runner.

To add another upstream, review its public source and lockfile, select a full commit on its public upstream main, record the supported Node version in the allowlist and confirm the project scripts used by the four validation jobs are compatible. Adapt the fixed commands explicitly if needed. Do not accept arbitrary repositories, branches or shell commands at dispatch time.

Local policy tests (Python 3, PyYAML and Node.js) and workflow lint:

```sh
python -m unittest discover -s tests
actionlint .github/workflows/validate.yml
```

These checks do not install upstream dependencies or perform the upstream build.

### Reviewed formatting preparation for the initial upstream

At this exact public commit, full-tree Nx formatting finds six upstream TypeScript files using the previous line layout for type unions or a multiline conditional. Before any of the four checks, the workflow verifies the six original SHA-256 byte hashes, runs the lockfile-installed Prettier debug check, formats only those paths, verifies six reviewed output SHA-256 hashes and compares TypeScript syntax trees. It also checks that the tracked diff contains exactly those six paths. The original source is fetched anonymously in each job, and these identical ephemeral formatting changes are never uploaded or committed.

The format job still runs the complete `npm run format:check -- --all` after preparation. Every failed preparation assertion or full-tree check fails the job. A new approved upstream revision needs its own review, and this six-file preparation is specific to the existing pinned revision.
