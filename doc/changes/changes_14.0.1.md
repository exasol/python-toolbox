# 14.0.1 - 2026-12-15

## Summary

This patch release fixes the workflow `dependency-update.yml` to create signed commits.

## Bugfixes

* #1016: Fixed workflow `dependency-update.yml` to make signed commits and `Git.get_latest_tag()` to ignore moving major version tags (e.g. `v14`)
