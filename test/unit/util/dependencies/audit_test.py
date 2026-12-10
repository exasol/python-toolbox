import contextlib
import json
import re
from collections.abc import Callable
from inspect import cleandoc
from pathlib import Path
from subprocess import CompletedProcess
from unittest import mock
from unittest.mock import Mock

import pytest

from exasol.toolbox.util.dependencies import audit
from exasol.toolbox.util.dependencies.audit import (
    PipAuditException,
    PoetryException,
    Vulnerabilities,
    Vulnerability,
    VulnerabilitySource,
    audit_poetry_files,
    export_dependencies_to_file,
    get_vulnerabilities,
    get_vulnerabilities_from_latest_tag,
    remove_duplicates,
)
from noxconfig import PROJECT_CONFIG


def completed_process(
    returncode: int = 0,
    stdout: str = "",
    stderr: str = "",
) -> CompletedProcess:
    return Mock(
        spec=CompletedProcess,
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )


@pytest.fixture
def mock_remove_duplicates(monkeypatch):
    mock = Mock()
    monkeypatch.setattr(audit, "remove_duplicates", mock)
    return mock


@pytest.fixture
def mock_audit_poetry_files(monkeypatch) -> Callable:
    """
    Return a contextmanager allowing to mock function
    audit.audit_poetry_files() with a specific return value.
    """

    @contextlib.contextmanager
    def func(return_value):
        mock = Mock(return_value=return_value)
        with monkeypatch.context() as m:
            m.setattr(audit, "audit_poetry_files", mock)
            yield

    return func


def pip_audit_side_effect(stdout: str = "", stderr: str = ""):
    pip_audit_result = completed_process(
        returncode=(0 if stderr == "" else 1),
        stdout=stdout,
        stderr=stderr,
    )
    return [
        completed_process(),  # poetry export passes
        pip_audit_result,
    ]


class TestVulnerability:
    @staticmethod
    def test_from_audit_entry(sample_vulnerability):
        result = sample_vulnerability.vulnerability
        assert result == Vulnerability(
            package=sample_vulnerability.vulnerability.package,
            id=sample_vulnerability.cve_id,
            aliases=[sample_vulnerability.vulnerability_id],
            fix_versions=[sample_vulnerability.fix_version],
            description=sample_vulnerability.description,
        )

    @staticmethod
    def test_security_issue_entry(sample_vulnerability):
        assert (
            sample_vulnerability.vulnerability.security_issue_entry
            == sample_vulnerability.security_issue_entry
        )

    @staticmethod
    @pytest.mark.parametrize(
        "reference, expected",
        [
            pytest.param(
                "CVE-2025-27516",
                "https://nvd.nist.gov/vuln/detail/CVE-2025-27516",
                id="CVE",
            ),
            pytest.param(
                "CWE-611",
                "https://cwe.mitre.org/data/definitions/611.html",
                id="CWE",
            ),
            pytest.param(
                "GHSA-cpwx-vrp4-4pq7",
                "https://github.com/advisories/GHSA-cpwx-vrp4-4pq7",
                id="GHSA",
            ),
            pytest.param(
                "PYSEC-2025-9",
                "https://github.com/pypa/advisory-database/blob/main/vulns/jinja2/PYSEC-2025-9.yaml",
                id="PYSEC",
            ),
        ],
    )
    def test_reference_links(sample_vulnerability, reference: str, expected: list[str]):
        result = Vulnerability(
            package=sample_vulnerability.vulnerability.package,
            id=reference,
            aliases=[],
            fix_versions=[sample_vulnerability.fix_version],
            description=sample_vulnerability.description,
        )

        assert result.reference_links == (expected,)

    @pytest.mark.parametrize(
        "aliases,expected",
        (
            pytest.param(["A", "PYSEC", "CVE", "GHSA"], "CVE", id="CVE"),
            pytest.param(["A", "PYSEC", "GHSA"], "GHSA", id="GHSA"),
            pytest.param(["A", "PYSEC"], "PYSEC", id="PYSEC"),
            pytest.param(["Z", "A"], "A", id="alphabetical_case"),
        ),
    )
    def test_vulnerability_id(self, sample_vulnerability, aliases: list[str], expected):
        result = Vulnerability(
            package=sample_vulnerability.vulnerability.package,
            id="DUMMY_IDENTIFIER",
            aliases=aliases,
            fix_versions=[sample_vulnerability.fix_version],
            description=sample_vulnerability.description,
        )

        assert result.vulnerability_id == expected

    def test_subsection_for_changelog_summary(self, sample_vulnerability):
        expected = cleandoc("""
            ### CVE-2025-27516 in jinja2:3.1.5

            An oversight in how the Jinja sandboxed environment interacts with the
            `|attr` filter allows an attacker that controls the content of a template
            to execute arbitrary Python code.

            #### References

            * https://github.com/advisories/GHSA-cpwx-vrp4-4pq7
            * https://nvd.nist.gov/vuln/detail/CVE-2025-27516
            """)
        assert (
            sample_vulnerability.vulnerability.subsection_for_changelog_summary
            == expected
        )


class TestExportDependenciesToFile:
    PACKAGES = [
        "astroid",
        "black",  # group - analysis
        "click",
        "colorama",
        "dill",
        "isort",  # group - dev
        "mccabe",
        "mypy-extensions",
        "packaging",
        "pathspec",
        "platformdirs",
        "pylint",  # main
        "ruff",  # optional-dependencies
        "tomli",
        "tomlkit",
        "typing-extensions",
    ]

    @staticmethod
    def extract_package_names(content) -> list[str]:
        return re.findall(
            r"^([a-zA-Z0-9\-_]+)(?===|>=|<=|>|<|@)", content, re.MULTILINE
        )

    @staticmethod
    @mock.patch("subprocess.run")
    def test_poetry_export_versions(mock_run, tmp_path):
        requirements_txt = tmp_path / "requirements.txt"
        mock_run.return_value = completed_process()

        def write_hashes(command, **kwargs):
            if " ".join(command) == "poetry self add poetry-plugin-export":
                return mock_run.return_value
            output_file = Path(command[command.index("-o") + 1])
            output_file.write_text(
                "astroid==4.0.4 --hash=sha256:deadbeef\n"
                "black==26.5.1 --hash=sha256:cafebabe\n"
                "click==8.4.0 --hash=sha256:deadbeef\n"
                "colorama==0.4.6 --hash=sha256:cafebabe\n"
                "dill==0.4.1 --hash=sha256:deadbeef\n"
                "isort==7.0.0 --hash=sha256:cafebabe\n"
                "mccabe==0.7.0 --hash=sha256:deadbeef\n"
                "mypy-extensions==1.1.0 --hash=sha256:cafebabe\n"
                "packaging==26.2 --hash=sha256:deadbeef\n"
                "pathspec==1.1.1 --hash=sha256:cafebabe\n"
                "platformdirs==4.9.6 --hash=sha256:deadbeef\n"
                "pylint==4.0.5 --hash=sha256:cafebabe\n"
                "ruff==0.14.14 --hash=sha256:deadbeef\n"
                "tomli==2.4.1 --hash=sha256:cafebabe\n"
                "tomlkit==0.15.0 --hash=sha256:deadbeef\n"
                "typing-extensions==4.15.0 --hash=sha256:cafebabe\n"
            )
            return mock_run.return_value

        mock_run.side_effect = write_hashes

        export_dependencies_to_file(
            output_file=requirements_txt, working_directory=tmp_path
        )

        content = requirements_txt.read_text()
        assert TestExportDependenciesToFile.extract_package_names(content) == (
            TestExportDependenciesToFile.PACKAGES
        )
        assert "--hash=" in content

    @staticmethod
    @mock.patch("subprocess.run")
    def test_poetry_export_command_includes_disable_pip(mock_run, tmp_path):
        requirements_txt = tmp_path / "requirements.txt"
        mock_poetry_export = completed_process()
        mock_run.side_effect = [mock_poetry_export]

        export_dependencies_to_file(
            output_file=requirements_txt, working_directory=tmp_path
        )

        assert mock_run.call_args.args[0] == (
            [
                "poetry",
                "export",
                "--format=requirements.txt",
                "--all-groups",
                "--all-extras",
                "-o",
                str(requirements_txt),
            ]
        )


class TestAuditPoetryFiles:
    @staticmethod
    @mock.patch("subprocess.run")
    def test_poetry_export_fails(mock_run):
        error_message = "Run poetry.lock to fix the lock file"
        mock_run.return_value = completed_process(returncode=1, stderr=error_message)

        with pytest.raises(PoetryException) as e:
            audit_poetry_files(working_directory=Path())
        assert e.value.stderr == error_message

    @staticmethod
    @mock.patch("subprocess.run")
    def test_found_vulnerability_passes(
        mock_run, sample_vulnerability, mock_remove_duplicates
    ):
        mock_run.side_effect = pip_audit_side_effect(
            stdout=sample_vulnerability.pip_audit_json,
            stderr="Found 1 known vulnerability in 1 package",
        )

        result = audit_poetry_files(working_directory=Path())
        assert result == sample_vulnerability.pip_audit_json
        assert mock_run.call_args_list[1].args[0] == [
            "pip-audit",
            "--disable-pip",
            "-r",
            "requirements.txt",
            "-f",
            "json",
        ]

    @staticmethod
    @mock.patch("subprocess.run")
    def test_pip_audit_failed_due_to_another_issue(mock_run, mock_remove_duplicates):
        error_message = (
            "ERROR:pip_audit._cli:Failed to upgrade `pip`:"
            " ['/tmp/tmpjcn9gz0d/bin/python', '-m', 'pip', 'install',"
            " '--upgrade', 'pip', 'wheel', 'setuptools']"
        )
        mock_run.side_effect = pip_audit_side_effect(stderr=error_message)

        with pytest.raises(PipAuditException) as e:
            audit_poetry_files(working_directory=Path())
        assert e.value.stderr == error_message


class TestVulnerabilities:
    @staticmethod
    def test_with_no_vulnerabilities(mock_audit_poetry_files):
        pip_audit_dict = {
            "dependencies": [
                {
                    "name": "exasol-toolbox",
                    "skip_reason": "Dependency not found on PyPI and could not be audited: exasol-toolbox (7.0.0)",
                },
                {"name": "alabaster", "version": "0.7.16", "vulns": []},
            ]
        }
        pip_audit_json = json.dumps(pip_audit_dict)
        with mock_audit_poetry_files(pip_audit_json):
            result = Vulnerabilities.load_from_pip_audit(working_directory=Path())

        assert result == Vulnerabilities(vulnerabilities=[])

    @staticmethod
    def test_with_vulnerability(sample_vulnerability, mock_audit_poetry_files):
        with mock_audit_poetry_files(sample_vulnerability.pip_audit_json):
            result = Vulnerabilities.load_from_pip_audit(working_directory=Path())

        assert result == Vulnerabilities(
            vulnerabilities=[sample_vulnerability.vulnerability]
        )

    @staticmethod
    def test_security_issue_dict(sample_vulnerability):
        vulnerabilities = Vulnerabilities(
            vulnerabilities=[sample_vulnerability.vulnerability]
        )
        result = vulnerabilities.security_issue_dict
        assert result == [sample_vulnerability.security_issue_entry]

    @staticmethod
    def test_report_json(sample_vulnerability):
        vulnerabilities = Vulnerabilities(
            vulnerabilities=[sample_vulnerability.vulnerability]
        )
        result = vulnerabilities.report_json
        assert result == sample_vulnerability.report_json


@pytest.mark.parametrize(
    "prefix,expected",
    [
        pytest.param("DUMMY", None, id="without_a_matching_prefix_returns_none"),
        pytest.param(
            f"{VulnerabilitySource.CWE.value.lower()}-1234",
            VulnerabilitySource.CWE,
            id="with_matching_prefix_returns_vulnerability_source",
        ),
    ],
)
def test_from_prefix(prefix: str, expected):
    assert VulnerabilitySource.from_prefix(prefix) == expected


class TestGetVulnerabilities:
    def test_with_mock(self, sample_vulnerability, mock_audit_poetry_files):
        with mock_audit_poetry_files(sample_vulnerability.pip_audit_json):
            result = get_vulnerabilities(PROJECT_CONFIG.root_path)

        # if successful, no errors & should be 1 due to mock
        assert isinstance(result, list)
        assert len(result) == 1


class TestGetVulnerabilitiesFromLatestTag:
    def test_with_mock(self, sample_vulnerability, mock_audit_poetry_files):
        with mock_audit_poetry_files(sample_vulnerability.pip_audit_json):
            result = get_vulnerabilities_from_latest_tag(
                root_path=PROJECT_CONFIG.root_path
            )

        # if successful, no errors & should be 1 due to mock
        assert isinstance(result, list)
        assert len(result) == 1


def req_entry(
    name: str,
    version: str,
    extra_args: str = "",
    marker: str = 'platform_system == "Linux"',
    hashes: int = 1,
    delimiter: str = "\\\n",
):
    result = f"{name}=={version} ; {marker}"
    hash_args = delimiter.join(f"--hash=sha256:H{i+1}" for i in range(hashes))
    if hash_args:
        result += f" {delimiter}{hash_args}"
    if extra_args:
        result += f" {delimiter}{extra_args}"
    return result + "\n"


LIB = req_entry("lib", "1.1.1")
NO_HASH = req_entry("lib", "1.1.1", hashes=0)
EXTRA_INDEX = req_entry(
    "lib", "1.1.1", hashes=0, extra_args="--extra-index-url https://abc"
)
DUPLICATE = req_entry("lib", "2.2.2")
WINDOWS = req_entry("lib", "3.3.3", marker='sys_platform == "win32"')
OTHER = req_entry("other", "1.1.1")
MULTI_HASH = req_entry("lib", "1.1.1", hashes=3)
SINGLE_LINE = req_entry("lib", "1.1.1", hashes=2, delimiter=" ")


@pytest.mark.parametrize(
    "dependencies, expected",
    [
        pytest.param("", "", id="empty"),
        pytest.param(LIB, LIB, id="no_duplicate"),
        pytest.param(WINDOWS, "", id="excluded_by_marker"),
        pytest.param(WINDOWS + LIB, LIB, id="keep_included_by_marker"),
        pytest.param(LIB + DUPLICATE, LIB, id="duplicate"),
        pytest.param(NO_HASH + DUPLICATE, NO_HASH, id="no_hash"),
        pytest.param(EXTRA_INDEX + DUPLICATE, EXTRA_INDEX, id="extra_index"),
        pytest.param(LIB + "\n" + DUPLICATE, LIB + "\n", id="empty_line"),
        pytest.param(LIB + OTHER + DUPLICATE, LIB + OTHER, id="later_duplicate"),
        pytest.param(MULTI_HASH + LIB, MULTI_HASH, id="hash_single_multi"),
        pytest.param(LIB + MULTI_HASH, LIB, id="hash_multi_single"),
        pytest.param(LIB + SINGLE_LINE, LIB, id="newline_multi_single"),
        pytest.param(SINGLE_LINE + LIB, SINGLE_LINE, id="newline_single_multi"),
    ],
)
def test_remove_duplicates(tmp_path, dependencies, expected) -> None:
    file = tmp_path / "requirements.txt"
    file.write_text(dependencies)
    remove_duplicates(file)
    assert file.read_text() == expected
