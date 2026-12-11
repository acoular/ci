# Acoular Organizational CI

This repository now uses a uv workspace. Shared tooling packages live under `packages/`, including `acoular-ruff` for common Ruff configuration and `acoular-sphinx` for shared website and documentation frame helpers.

## Python versions
- The workflows assumes that there exists a repository variable `SUPPORTED_PYTHON_VERSIONS` with value `["3.10", "3.11", "3.12", "3.13"]` and `LATEST_PYTHON_VERSION` with value `3.13` or similar that lists the supported Python versions of the package. **Note**: need to use double quotes for the array and no quotes for a single version.
- These are configured as organizational variables so do not need to be set explicitly. However, they can be overriden by setting them in the repository or environment scope.

## Permissions
- Permissions are set *restrictive* for the entire organization. This means that specific permissions need to be configured for every workflow.
- **Only** define permissions in `workflow.yml` if it is really necessary. E.g., `contents: read` is the default and not needed. Defining this would make it cumbersome to change defaults. Nonetheless, we add a `contents: read` block to the top of each workflow to keep CodeQL happy and doubly enforce least priviledge.

## Secrets
- We configure CI such that all secrets and access tokens are defined in environments. This allows for granular control of access. Additionally, every GitHub workflow that requires access to an environment secret should require additional approval by select accounts (not teams).

## Environments
Environments are hardcoded. Currently, there are
- `anaconda` (default branch only, requires approval, `ANACONDA_TOKEN` secret)
- `dependency-bumps` (tag releases, requires approval, `ACOULAR_ORG_BOT_TOKEN` secret)
- `gh-pages` (only gh-pages)
- `pypi` (only master-branch, requires approval)
- `testpypi`

### Downstream dependency bumps
Pushing a `brand-v*`, `ruff-v*`, or `sphinx-v*` tag opens one pull request in each Acoular repository that pins the released package. The PR updates matching `pyproject.toml` entries and regenerates every `uv.lock` file.

Create the `dependency-bumps` environment and add `ACOULAR_ORG_BOT_TOKEN`: a fine-grained token from the Acoular automation account with **Contents: read and write** and **Pull requests: read and write** access to `ci`, `acoular`, `website`, `rotacoular`, and `spectacoular` (the matrix in `bump-downstream-dependencies.yml`; one job per repository, so one failing repository does not block the others). A fine-grained token only reaches repositories of one owner, so `adku1173/acoupipe` needs its own `ACOUPIPE_BOT_TOKEN` in the same environment, with the same permissions on that repository; without it the acoupipe job is skipped with a warning. To repeat the bumps for an existing tag (e.g. after a failed run), start the workflow manually and enter the tag. Require the usual approval before it is released to the workflow.

## Deployment
- **PyPI** and TestPyPI deployments use [trusted publishing](https://docs.pypi.org/trusted-publishers/). This means that we do not need a secret or token in GitHub. Instead, we configure a specific GitHub environment as trusted source on the PyPI side. If we select this environment in the GitHub workflow, short-lived access tokens will be generated on demand automatically.
- **Anaconda** uses an access token. The token needs to be generated on the [Anaconda website or CLI](https://www.anaconda.com/docs/tools/anaconda-org/admin-guide/tokens) (scope: "Allow all operations on Conda repositories"). Add it as `ANACONDA_TOKEN` to the `anaconda` environment of every publishing repository; it expires yearly and must be renewed.

## PortAudio
- The `tests`, `docs`, and `coverage` reusable workflows install PortAudio by default.
- Repositories that do not need PortAudio can disable this setup with the optional `setup_portaudio` input:

```yaml
jobs:
  tests:
    uses: acoular/ci/.github/workflows/tests.yml@main
    with:
      src_dir: acoupipe
      setup_portaudio: false
```

- The setup actions (`setup-portaudio`, `setup-pandoc`, `setup-graphviz`) detect the platform from `runner.os`, so they work on any runner label (`ubuntu-latest`, `ubuntu-24.04`, `macos-15`, ...). They take no inputs.

## Testing changes to this repository
- Changes to `.github/actions/**` are tested by the `self-test` workflow on every PR, using the actions from the PR branch (`./.github/actions/...`) on all runner images. It also runs weekly to catch runner image changes early.
- The reusable workflows reference the actions as `@main`, so test action changes in a PR here instead of pushing to `main`.

## Labeler
- The `labeler` reusable workflow automatically applies labels to pull requests based on the files changed.
- It uses the [actions/labeler](https://github.com/actions/labeler) action with rules defined in `.github/labeler.yml`.
- To use it, add a workflow that calls this reusable workflow and create a `labeler.yml` configuration file.
