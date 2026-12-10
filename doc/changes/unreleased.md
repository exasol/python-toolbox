# Unreleased

## Summary

This release removes the code for creating security issues, as project-keeper
no longer supports it (see exasol/project-keeper#808). This is a breaking change:

* Removed the GitHub action `security-issues`
* Removed the CLI commands `tbx security`command group

## Features

* #1016: Allowed reporting vulnerabilities with duplicate entries in `requirements.txt`

## Bugfixes

* #1014: Fixed reporting of fixed vulnerabilities in nox session `release:prepare`

## Refactoring

* #1009: Fixed Sonar issues in test files
* #987: Removed code creating security issues
   * Removed GitHub action `security-issues`
   * Removed `tbx security` CLI and module `exasol.toolbox.tools.security`
