import sys

import pytest
from packaging.version import Version

from exasol.toolbox.config import (
    DOCS_PYTHON_VERSION,
    BaseConfig,
)


@pytest.fixture
def requires_docs_python_version():
    """
    Expect tests of the documentation to fail below the Python version required
    for it, as the `docs` extra does not install its dependencies there.
    """
    if sys.version_info[:2] < Version(DOCS_PYTHON_VERSION).release:
        pytest.xfail(f"documentation requires Python {DOCS_PYTHON_VERSION}")


@pytest.fixture
def test_project_config_factory(tmp_path):
    def _test_project_config(**kwargs) -> BaseConfig:
        defaults = {
            "root_path": tmp_path,
            "project_name": "test",
        }
        config = {**defaults, **kwargs}
        return BaseConfig(**config)

    return _test_project_config
