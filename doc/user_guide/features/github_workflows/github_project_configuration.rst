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

PTB version 14 and higher by default assume `Trusted Publishing
<trusted_publishing_>`_ for publishing releases to PyPI which is a breaking
change regarding your workflows and the CI setup. See the changelog for
details.

Before using the generated release workflow, each project maintainer must
ensure the following configuration.  This is a manual, per-project
prerequisite. Complete the registration before releasing with the generated
workflow. Once registered, PyPI publishing uses Trusted Publishing and does
not need a PyPI API token.

On `PyPI <pypi_>`_ register a Trusted Publisher for the project's
package. This requires administration permissions in PyPI. Use the following
settings:

* Publisher: GitHub Actions
* Repository owner and name: The org and name of the current GitHub project
* Workflow filename: ``.github/workflows/cd.yml``
* GitHub environment: ``pypi``

In the GitHub repository under *Settings, Environments*:

* Create a GitHub environment called ``pypi``.  The name must match the one
  configured for the PyPI Trusted Publisher.
* Add deployment restrictions, e.g. required reviewers.

.. _trusted_publishing: https://docs.pypi.org/trusted-publishers
.. _pypi: https://pypi.org/

Disabling Trusted Publishing
----------------------------

In case your project cannot use Trusted Publishing for some reason, as a last
resort you can disable Trusted Publishing and fall back to using a classic
token.

In file ``.workflow-patcher.yml`` add

.. code-block:: yaml
   :emphasize-lines: 11-12

    workflows:
      - name: cd
        step_customizations:
          - action: REPLACE
            job: publish-to-pypi
            step_id: publish-to-pypi
            content:
              - name: Publish to PyPI
                id: publish-to-pypi
                # replace <hash> by the hash code from original file cd.yml
                uses: pypa/gh-action-pypi-publish@<hash>
                with:
                  password: ${{ secrets.PYPI_TOKEN }}

.. note::

   Job ``publish-to-pypi`` still will have the permission ``id-token: write``
   which is not required when using a classic token.
