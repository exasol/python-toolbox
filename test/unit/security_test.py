import os
from contextlib import contextmanager

import pytest

from exasol.toolbox.tools import security


@contextmanager
def empty_path():
    """Make sure the PATH environment variable is empty."""
    old_path = os.environ["PATH"]
    os.environ["PATH"] = ""
    yield
    os.environ["PATH"] = old_path


@pytest.mark.parametrize(
    "reference, expected",
    [
        pytest.param(
            "CVE-2025-27516",
            (["CVE-2025-27516"], []),
            id="CVE_identified_with_link",
        ),
        pytest.param(
            "CWE-611",
            ([], ["CWE-611"]),
            id="CWE_identified_with_link",
        ),
        pytest.param(
            "GHSA-cpwx-vrp4-4pq7",
            ([], []),
            id="GHSA_link",
        ),
        pytest.param(
            "PYSEC-2025-9",
            ([], []),
            id="PYSEC_link",
        ),
    ],
)
def test_identify_pypi_references(reference: str, expected):
    actual = security.identify_pypi_references([reference])
    assert actual == expected


class TestFromPipAudit:
    @staticmethod
    def test_no_vulnerability_returns_empty_list():
        actual = set(security.from_pip_audit("{}"))
        assert actual == set()

    @staticmethod
    def test_convert_vulnerability_to_issue(sample_vulnerability):
        actual = next(
            security.from_pip_audit(sample_vulnerability.nox_dependencies_audit)
        )
        assert actual == sample_vulnerability.security_issue
