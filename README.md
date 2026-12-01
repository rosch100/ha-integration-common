# ha-integration-common

Shared CI, release and configuration for Home Assistant custom integrations
(`ha-powermaster`, `ha-powerchute`). This repository is the single source of truth for these files.

## Contents

| Path | Purpose |
|---|---|
| `.github/workflows/ha-ci.yml` | Reusable CI: Ruff, pytest, HACS validate, hassfest, drift check |
| `.github/workflows/ha-release.yml` | Reusable HACS release for tags `v*` |
| `.github/workflows/ha-actionlint.yml` | Reusable actionlint for the calling repository |
| `.github/workflows/ci.yml` | CI of this repository: Ruff, tests with 100 % coverage, shellcheck |
| `.github/workflows/lint.yml` | actionlint for the workflow files of this repository |
| `tests/` | Tests of the shared module and of `scripts/check-drift.sh` |
| `scripts/check-drift.sh` | Checks that a consumer repository matches the templates |
| `templates/` | Files that consumers must keep identical (see drift check) |
| `modules/shutdown_calibration.py` | Automatic calibration of the shutdown settings (retry backoff, OS shutdown source, problem log); copied into `custom_components/<domain>/` |

## Checks of this repository

Run locally (Python 3.14):

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check .
pytest --cov=shutdown_calibration --cov-fail-under=100
shellcheck scripts/*.sh
```

- `tests/test_shutdown_calibration.py` covers the shared module completely.
- `tests/test_check_drift.py` builds a matching and a diverging consumer repository in a temporary
  folder and checks that `scripts/check-drift.sh` accepts the first and rejects the second.

## Using it in an integration repository

Pin the reusable workflows to a commit SHA (Dependabot updates these pins).

`.github/workflows/ci.yml`:

```yaml
jobs:
  ci:
    uses: rosch100/ha-integration-common/.github/workflows/ha-ci.yml@<sha> # v1.0.1
    permissions:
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

## Shared configuration

The consumer keeps copies of these files, because GitHub, pre-commit, dependabot and Ruff
cannot read them from another repository. The CI job `Shared config drift` fails when a copy
differs from the template:

- `pytest.ini`
- `.pre-commit-config.yaml`
- `.github/dependabot.yml`
- `.github/workflows/actionlint.yml`
- `scripts/requirements-test.txt`
- `custom_components/<domain>/shutdown_calibration.py` (copy of `modules/shutdown_calibration.py`)
- `[tool.ruff]` section of `pyproject.toml`
- `.gitignore`: every line of `templates/gitignore-base` must be present

Project-specific content (name, description, dependencies, integration code) stays in the consumer.

To change shared configuration: change the template here, release a new tag, and update the copies
in the consumers. The shared module is a plain copy as well: change `modules/shutdown_calibration.py`
here and copy it to every consumer in the same change, or the drift check fails there.

## License

Apache License 2.0, see [LICENSE](LICENSE).
