# Unreleased

## Summary

Added support for Python 3.15. Projects that do not override `python_versions` will 
have Python 3.15 added to their CI matrix  when they next run `nox -s workflow:generate`.

## Features

* #1033: Added Python 3.15 support in the python_versions` in `BaseConfig`
