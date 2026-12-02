.. _developer_guide:

:octicon:`tools` Developer Guide
================================


.. toctree::
    :maxdepth: 2

    ../design
    plugins
    agent_skills

Deprecating Features
--------------------

When you plan to deprecate one of the PTB's features, you can give the users a
warning and period of time to prepare and adapt to the planned breaking
change.

For doing so:

* Add a comment and a constant to the file containing the nox session, e.g.:

  .. code-block:: python

      # The relevant nox session will be removed in:
      # https://github.com/exasol/python-toolbox/issues/...
      FEATURE_DEPRECATION_DATE = "2026-12-23"
* Add a warning to the resp. nox session, e.g.

  .. code-block:: python

      session.warn(
          f'Warning: Nox session "{session.name}" is deprecated "
          f"and will be removed on {FEATURE_DEPRECATION_DATE}."
      )
