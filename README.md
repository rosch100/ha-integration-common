# ha-integration-common

Shared CI, release and configuration for Home Assistant custom integrations
(`ha-powermaster`, `ha-powerchute`). This repository is the single source of truth for these files.

## Contents

| Path | Purpose |
|---|---|
| `.github/workflows/ha-ci.yml` | Reusable CI: Ruff, pytest, HACS validate, hassfest, drift, Marketplace readiness (nightly only when `main` changed) |
| `.github/workflows/ha-release.yml` | Reusable HACS release for tags `v*` |
| `.github/workflows/ha-actionlint.yml` | Reusable actionlint for the calling repository |
| `.github/workflows/ci.yml` | CI of this repository: Ruff, tests with 100 % coverage, shellcheck (nightly only when `main` changed) |
| `.github/workflows/lint.yml` | actionlint for the workflow files of this repository |
| `tests/` | Tests of the shared module and of `scripts/check-drift.sh` |
| `scripts/check-drift.sh` | Checks that a consumer repository matches the templates |
| `scripts/check-marketplace.sh` | Checks Marketplace/HACS readiness (categories, brand icons, CONFIG_SCHEMA) |
| `templates/` | Files that consumers must keep identical (see drift check) |
| `modules/shutdown_calibration.py` | Automatic calibration of the shutdown settings (retry backoff, OS shutdown source, problem log); copied into `custom_components/<domain>/` |
| `modules/os_shutdown_measurement.py` | Pure helpers to parse and store measured OS shutdown duration; copied into `custom_components/<domain>/` |
| `modules/os_shutdown_measure.py` | Home Assistant helpers for OS shutdown measurement (Store, Supervisor host logs with timestamps, guided/ping); copied into `custom_components/<domain>/`; covered by consumer tests. Host-log measurement needs Home Assistant 2026.12 and Supervisor. |
| `modules/controls.py` | Shared writable config entity bases (`IntegrationControl`, `OptionControl`, `OptionSwitch`); copied into `custom_components/<domain>/` |

## Checks of this repository

Run locally (Python 3.14):

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check .
pytest --cov=shutdown_calibration --cov=os_shutdown_measurement --cov-fail-under=100
shellcheck scripts/*.sh
```

- `tests/test_shutdown_calibration.py` and `tests/test_os_shutdown_measurement.py` cover the pure shared modules completely.
- `modules/os_shutdown_measure.py` and `modules/controls.py` need Home Assistant; they are covered by the consumer integration tests.
- `tests/test_check_drift.py` builds a matching and a diverging consumer repository in a temporary
  folder and checks that `scripts/check-drift.sh` accepts the first and rejects the second.
- `tests/test_check_marketplace.py` checks that `scripts/check-marketplace.sh` accepts a catalog-ready
  consumer and rejects missing categories, bad brand icons, or a missing `CONFIG_SCHEMA`.

## Using it in an integration repository

Pin the reusable workflows to a commit SHA (Dependabot updates these pins).

`.github/workflows/ci.yml`:

```yaml
jobs:
  ci:
    uses: rosch100/ha-integration-common/.github/workflows/ha-ci.yml@<sha> # v1.0.1
    permissions:
      actions: read
      contents: read
      pull-requests: write
    with:
      domain: <integration-domain>
      lint-only: ${{ github.event.inputs.lint-only == 'true' }}
      skip-coverage: ${{ github.event.inputs.skip-coverage == 'true' }}
```

`.github/workflows/release.yml` (tags `v*`):

```yaml
jobs:
  release:
    uses: rosch100/ha-integration-common/.github/workflows/ha-release.yml@<sha> # v1.0.1
    permissions:
      contents: write
    with:
      domain: <integration-domain>
```

`.github/workflows/actionlint.yml` uses the template `templates/github/workflows/actionlint.yml`
unchanged.

`.github/workflows/auto-merge.yml` uses the template `templates/github/workflows/auto-merge.yml`
unchanged (enables squash auto-merge on non-draft same-repo PRs).

`.coderabbit.yaml` uses the template `templates/coderabbit.yaml` unchanged. Install the
[CodeRabbit GitHub App](https://github.com/apps/coderabbitai/installations/new) on the consumer
repository. Apply `templates/github/rulesets/required-ci.json` as a repository ruleset and set
`allow_auto_merge=true` so Dependabot/feature PRs merge after CI.

## Shared configuration

The consumer keeps copies of these files, because GitHub, pre-commit, dependabot and Ruff
cannot read them from another repository. The CI job `Shared config drift` fails when a copy
differs from the template:

- `pytest.ini`
- `.pre-commit-config.yaml`
- `.coderabbit.yaml`
- `.github/dependabot.yml`
- `.github/workflows/actionlint.yml`
- `.github/workflows/auto-merge.yml`
- `scripts/requirements-test.txt`
- `custom_components/<domain>/shutdown_calibration.py` (copy of `modules/shutdown_calibration.py`)
- `custom_components/<domain>/os_shutdown_measurement.py` (copy of `modules/os_shutdown_measurement.py`)
- `custom_components/<domain>/os_shutdown_measure.py` (copy of `modules/os_shutdown_measure.py`)
- `custom_components/<domain>/controls.py` (copy of `modules/controls.py`)
- `[tool.ruff]` section of `pyproject.toml`
- `.gitignore`: every line of `templates/gitignore-base` must be present

Project-specific content (name, description, dependencies, integration code) stays in the consumer.

To change shared configuration: change the template here, release a new tag, and update the copies
in the consumers. Shared modules are plain copies as well: change the file under `modules/` here
and copy it to every consumer in the same change, or the drift check fails there.

## License

Apache License 2.0, see [LICENSE](LICENSE).
