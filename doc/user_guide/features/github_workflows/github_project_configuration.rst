.. _github_project_configuration:

GitHub Project Configuration
============================

Branch Protection
-----------------

The best and most maintainable way to have solid branch protection
(:code:`Settings/Branches/main`) is to require the workflow :code:`Merge Gate / Allow
Merge` to pass successfully. Additionally, if it makes sense for your project,
you can further require that ``SonarCloud Code Analysis`` passes.

.. note::
   Setting the required status checks to pass before merging is only possible
   after running a CI build at **least once** on the affected branch.

.. _manual_approval:

Manual Approval
---------------

If your CI workflow involves slow or expensive steps, you can guard these to be
executed only after manual approval. The CI workflow will automatically create
a GitHub environment named :code:`manual-approval`. You only need to add
reviewers in (:code:`Settings/Environments/manual-approval`) and move the
steps to be guarded into the related section in job :code:`slow-checks` in
file :code:`.github/workflows/merge-gate.yml`.

Secrets
-------

For accessing specific services in the internet, your project often needs a
related *token* or other credentials. These credentials can be acquired by
registering on the service's website.

In many cases, your company or organization may manage the credentials
centrally and enable the use in multiple projects. The credentials can be
managed as Secrets in GitHub and can be made accessible to GitHub projects and
used by their workflows.

In summary, your GitHub project may have individual secrets and/or secrets
inherited from the enclosing GitHub *Organization*. As soon as a secret is
accessible to your project, your GitHub workflows can use it and probably will
map it to *environment variables* that are used by your CI/CD automation.

* **SONAR_TOKEN**: See :ref:`Sonar Configuration <sonar_configuration>`.
  If your repository uses a different secret name, override
  :py:attr:`exasol.toolbox.config.BaseConfig.sonar_token_name` in your project
  configuration.

PyPI Trusted Publishing
-----------------------

Before using the generated release workflow, each project maintainer must
register a Trusted Publisher for the project's package on `PyPI <pypi_>`_:

* Publisher: GitHub Actions.
* Repository owner and name: the consuming project's GitHub identity.
* Workflow filename: ``.github/workflows/cd.yml``.
* GitHub environment: ``pypi``.

Create or configure the ``pypi`` environment in the repository under
:code:`Settings/Environments`. Add deployment restrictions or required reviewers
there if appropriate for your release process. The environment name must match the
one configured for the PyPI Trusted Publisher.

This is a manual, per-project prerequisite. Complete the registration before
releasing with the generated workflow. Once registered, PyPI publishing uses
Trusted Publishing and does not need a PyPI API token.

.. _pypi: https://pypi.org/
