.. _features:

Features
========

.. toctree::
   :maxdepth: 2
   :hidden:

   formatting_code/index
   github_workflows/index
   documentation/index
   creating_a_release
   managing_dependencies/index
   git_hooks/index
   metrics/collecting_metrics
   agent_skills/index

Uniform Project Layout
----------------------

The PTB expects a default project layout following "convention over
configuration". :ref:`Initial files and directories <Getting Started>` in new
projects are created by a *Cookiecutter* `project-template
<project_template_>`_.

.. _project_template: https://github.com/exasol/python-toolbox/tree/main/project-template

Nox
---

The task runner `Nox <nox_>`_ is the most central tool when interacting with
the PTB. The toolbox itself provides various standard tasks (so-called *Nox
sessions*).

.. _nox: https://nox.thea.codes/en/stable

Central files in regards to nox and the toolbox are:

- ``noxfile.py``: Standard nox configuration/setup file
- ``noxconfig.py``: Exasol-specific file containing additional information needed by the standard tasks of the toolbox

Important Nox Commands
^^^^^^^^^^^^^^^^^^^^^^

Use :code:`nox -l` to show the current list of sessions for your project

Common examples are as follows:

* :code:`nox -s format:fix` applies formatting changes.
* :code:`nox -s test:unit` runs unit tests.
* :code:`nox -s workflow:generate -- all` updates PTB workflow files.

For more details, see the dedicated sections on specific features including
formatting, GitHub workflows, dependency management, release preparation, and
code-quality reporting.
