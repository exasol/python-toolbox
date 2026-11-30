# 13.0.0 - 2026-11-30

## Summary

In this major release, we:

* Dropped the Nox sessions `test:coverage` and `project:check`
* Modified the Nox sessions `test:unit` and `test:integration` to accept one or more
  files or directories via `--paths`
* Raised the minimum supported Python version from 3.11 to 3.11.5, as later versions of
  `soupsieve` no longer support earlier patch releases and the vulnerability in
  `soupsieve` for Python 3.11 could not otherwise be resolved.

## Security Issues

This release fixes vulnerabilities by updating dependencies:

| Dependency | Vulnerability | Affected | Fixed in |
|------------|---------------|----------|----------|
| soupsieve | CVE-2026-126190 | 2.10 | 4.0.0 |
| soupsieve | CVE-2026-126191 | 2.10 | 3.0.2 |
| soupsieve | CVE-2026-126193 | 2.10 | 3.0.2 |

## Refactoring

* #998: Raised `requires-python` to `>=3.11.5,<4.0`
* #939:
   * Removed Nox session `test:coverage`
   * Removed Nox session `project:check`
   * Modified Nox sessions `test:unit` and `test:integration` to accept one or more files or directories via `--paths`, overriding the default test directory
* #1001: Updated CLI option and documentation for nox sessions `test:*`

## Dependency Updates

### `main`

* Updated dependency `coverage:7.17.0` to `7.18.0`
* Updated dependency `cyclonedx-bom:7.5.0` to `7.6.0`
* Updated dependency `mypy:2.4.0` to `2.4.1`
* Updated dependency `pydantic:2.14.1` to `2.14.4`
* Updated dependency `pylint:4.1.3` to `4.1.5`
* Updated dependency `pysonar:1.10.0.5888` to `1.11.0.6012`
* Updated dependency `pytest:9.1.1` to `9.2.0`
* Updated dependency `sphinx-design:0.7.0` to `0.8.0`
* Updated dependency `sphinx-toolbox:4.3.1` to `4.4.0`
* Updated dependency `typer:0.27.3` to `0.29.3`
* Updated dependency `zizmor:1.31.1` to `1.33.1`

### `dev`

* Updated dependency `types-pyyaml:6.0.12.20260906` to `6.0.12.20261122`
