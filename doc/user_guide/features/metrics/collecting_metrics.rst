Measuring Code Quality
======================

The PTB uses various Nox sessions incl. linting and tests to collect code-quality data
and upload the results to Sonar for aggregation and review.

.. toctree::
   :maxdepth: 2
   :hidden:

   sonar
   ignore_findings

.. _generated_metrics:

Overview
++++++++

The PTB code-quality flow has three stages:

1. Run linting and test sessions that generate artifact files.
2. Collect and validate those artifacts in ``report.yml``.
3. Upload the consolidated results with ``sonar:check``.

The individual tools still produce the raw data, but Sonar is the main place
where PTB projects review the combined results in CI.


Generate Code Quality Results
+++++++++++++++++++++++++++++

For each result type, there is a dedicated nox session, generating one or multiple
files and based on a selected external Python tool.

.. list-table::
   :header-rows: 1
   :widths: 4 3 5

   * - Nox session
     - Generated files
     - Based on
   * - ``lint:code``
     - ``.lint.json``
     - ``pylint``
   * - ``lint:security``
     - ``.security.json``
     - ``bandit``
   * - ``test:unit -- --coverage``
     - ``.coverage``
     - ``coverage``
   * - ``test:integration -- --coverage``
     - ``.coverage``
     - ``coverage``

These results are computed for each element in your build matrix, e.g. for
each Python version defined in constant ``PROJECT_CONFIG`` in file
``noxconfig.py``.

The GitHub workflows of your project can use a build matrix and multiple test
workflows, for example to distinguish fast and slow tests.

The test workflows can use CLI option ``--paths`` supported by both nox
sessions ``test:unit`` and ``test:integration`` to only run a subset of the
tests in specific directories or files:

.. code-block:: shell

    poetry run -- nox -s test:integration -- \
       --paths test/gpu test/test_regression.py \
       --coverage

Still, option ``--coverage`` enables to collect coverage data and pass it to
SonarQube analysis for aggregation and reporting.


Report Code Quality Results
+++++++++++++++++++++++++++

The PTB uses only the results associated with the Python version specified by
:meth:`exasol.toolbox.config.BaseConfig.minimum_python_version`.

In CI, workflow ``report.yml`` downloads the previously generated artifacts and
then runs the following Nox sessions:

+--------------------------+----------------------------------------------------------+
| Nox session              | Actions                                                  |
+==========================+==========================================================+
| ``artifacts:copy``       | * Combines coverage artifacts from various test sources  |
|                          |   (unit, integration ...)                                |
|                          | * Copies downloaded artifacts to their parent directory  |
+--------------------------+----------------------------------------------------------+
| ``artifacts:validate``   | * Verifies that the ``.lint.json``, ``.security.json``,  |
|                          |   and ``.coverage`` are present                          |
|                          | * Checks that each file contains the expected attributes |
|                          |   for that file type                                     |
+--------------------------+----------------------------------------------------------+
| ``sonar:check``          | * Creates ``ci-coverage.xml`` from ``.coverage``         |
|                          | * Uploads lint, security, and coverage data to Sonar     |
+--------------------------+----------------------------------------------------------+

After that, Sonar becomes the main review surface for combined PTB
code-quality results, see the dedicated subsections for details on
configuration and handling findings.
