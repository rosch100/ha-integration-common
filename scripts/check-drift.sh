#!/usr/bin/env bash
# Verifies that a consumer repository still matches the shared templates.
# Usage (from the consumer repository root): check-drift.sh <shared-dir> <domain>
set -euo pipefail

shared="${1:?usage: check-drift.sh <shared-dir> <domain>}"
domain="${2:?usage: check-drift.sh <shared-dir> <domain>}"
templates="${shared}/templates"
modules="${shared}/modules"
failed=0

fail() {
  echo "::error::$1"
  failed=1
}

# Files that must be identical to their template.
identical=(
  "pytest.ini:${templates}/pytest.ini"
  ".pre-commit-config.yaml:${templates}/.pre-commit-config.yaml"
  ".coderabbit.yaml:${templates}/coderabbit.yaml"
  ".github/dependabot.yml:${templates}/github/dependabot.yml"
  ".github/workflows/actionlint.yml:${templates}/github/workflows/actionlint.yml"
  ".github/workflows/auto-merge.yml:${templates}/github/workflows/auto-merge.yml"
  "scripts/requirements-test.txt:${templates}/requirements-test.txt"
  "custom_components/${domain}/shutdown_calibration.py:${modules}/shutdown_calibration.py"
  "custom_components/${domain}/os_shutdown_measurement.py:${modules}/os_shutdown_measurement.py"
  "custom_components/${domain}/os_shutdown_measure.py:${modules}/os_shutdown_measure.py"
  "custom_components/${domain}/controls.py:${modules}/controls.py"
)
for pair in "${identical[@]}"; do
  target="${pair%%:*}"
  template="${pair#*:}"
  if [ ! -f "$target" ]; then
    fail "${target} fehlt"
  elif ! cmp -s "$target" "$template"; then
    fail "${target} weicht von der gemeinsamen Vorlage ${template#"${shared}/"} ab"
  fi
done

# The [tool.ruff] section of pyproject.toml (everything from its header to the end of the file).
if [ ! -f pyproject.toml ]; then
  fail "pyproject.toml fehlt"
elif ! awk '/^\[tool\.ruff/{f=1} f' pyproject.toml | cmp -s - "${templates}/pyproject-ruff.toml"; then
  fail "Der Abschnitt [tool.ruff] in pyproject.toml weicht von templates/pyproject-ruff.toml ab"
fi

# Every line of the shared .gitignore base must be present in the consumer .gitignore.
if [ ! -f .gitignore ]; then
  fail ".gitignore fehlt"
else
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in
      ""|\#*) continue ;;
    esac
    if ! grep -qxF -- "$line" .gitignore; then
      fail ".gitignore fehlt die gemeinsame Zeile: ${line}"
    fi
  done < "${templates}/gitignore-base"
fi

# The integration folder must match the domain passed by the caller.
if [ ! -f "custom_components/${domain}/manifest.json" ]; then
  fail "custom_components/${domain}/manifest.json fehlt (domain: ${domain})"
fi

if [ "$failed" -ne 0 ]; then
  echo "Gemeinsame Konfiguration weicht ab. Bitte die Vorlage aus ha-integration-common übernehmen."
  exit 1
fi
echo "Gemeinsame Konfiguration stimmt mit den Vorlagen überein."
