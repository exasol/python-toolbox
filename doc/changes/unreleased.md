# Unreleased

## Summary

**Breaking change:** Sphinx and its extensions moved to the `docs` extra, which requires
Python 3.13. The PTB itself still supports Python 3.11.5 and later.

Projects with documentation need to:

* include Python 3.13 or later in `python_versions`
* declare their own `docs` extra, which the documentation workflows install:
  ```toml
  [project.optional-dependencies]
  docs = ["exasol-toolbox[docs]"]
  ```
  and install it locally with `poetry install --extras docs`
* regenerate the GitHub workflows with `nox -s workflow:generate -- all`
* if needed, adapt to Sphinx 9 and myst-parser 5. If `autodoc` fails to import a module,
  set `autodoc_use_legacy_class_based = True` in `doc/conf.py`

## Refactoring

* Moved the documentation dependencies to the `docs` extra and added
  `BaseConfig.docs_python_version`
* Adapted `sphinx-multiversion` to Sphinx 9 and raised `sphinx-inline-tabs`, whose older
  releases fail with docutils 0.23
