# 14.0.0 - 2026-12-14

## Summary

This release adds support for PyPI Trusted Publishing. This includes breaking changes in the default workflows and may impact file `.workflow-patcher.yml`.

The release also removes the code for creating security issues, as project-keeper no longer supports it (see exasol/project-keeper#808). This is a breaking change, too.

## Breaking Changes

* Removed the GitHub action `security-issues`
* Removed the CLI commands `tbx security`command group

### Breaking Changes related to Trusted Publishing

The next PTB major version by default will assume [Trusted Publishing](https://docs.pypi.org/trusted-publishers/) which is a breaking change regarding your workflows and the CI setup.

* You need to follow the setup instructions in the user guide or patch the workflows to use token-based publishing to PyPI.
* For the changes in PyPI you will need PyPI administration permissions.

Additionally there are breaking changes to the workflows
* GitHub workflow file `cd.yml`:
  * Renamed job ID `build-and-publish` to `build-artifacts`
* GitHub workflow file `build-and-publish.yml`:
  * Secret `PYPI_TOKEN` has been removed
  * Renamed job ID `build-and-publish` to `build-artifacts`
  * Renamed step `build-artifacts` to `build-distributions`
  * Removed step `publish-release-to-pypi`
  * Removed step `publish-release-to-github`

In case you have a file `.workflow-patcher.yml` relying on one of these items:
* Update file `.workflow-patcher.yml` to refer to the new IDs
* Modify the applied changes if required

## Features

* #1016: Allowed reporting vulnerabilities with duplicate entries in `requirements.txt`
* #1017: Added support for Trusted Publishing

## Bugfixes

* #1014: Fixed reporting of fixed vulnerabilities in nox session `release:prepare`
* Fixed `release:trigger` hanging when git tag signing is enabled by passing a message to `git tag`

## Documentation

* #1021: Added instructions for disabling Trusted Publishing to the User Guide

## Refactoring

* #1009: Fixed Sonar issues in test files
* #987: Removed code creating security issues
   * Removed GitHub action `security-issues`
   * Removed `tbx security` CLI and module `exasol.toolbox.tools.security`

## Dependency Updates

### `main`

* Updated dependency `black:26.10.1` to `26.12.0`
* Added dependency `packaging:26.4`
* Updated dependency `pylint:4.1.5` to `4.2.0`

### `dev`

* Updated dependency `types-pyyaml:6.0.12.20261122` to `6.0.12.20261206`
