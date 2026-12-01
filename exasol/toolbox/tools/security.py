"""This module contains security related CLI tools and code"""

from __future__ import annotations

import json
import re
import subprocess  # nosec: B404 - risk of subprocess is accepted
import sys
from collections.abc import (
    Generator,
    Iterable,
)
from dataclasses import (
    asdict,
    dataclass,
)
from enum import Enum
from functools import partial
from inspect import cleandoc

import typer

stdout = print
stderr = partial(print, file=sys.stderr)


# Note: In the long term we may want to adapt the official CVE json schema
# https://github.com/CVEProject/cve-schema/blob/master/schema/v5.0/CVE_JSON_5.0_schema.json
@dataclass(frozen=True)
class Issue:
    cve: str
    cwe: str
    description: str
    coordinates: str
    references: tuple


def _issues(input) -> Generator[Issue]:
    lines = (l for l in input if l.strip() != "")
    for line in lines:
        obj = json.loads(line)
        yield Issue(**obj)


def _issues_as_json_str(issues):
    for issue in issues:
        issue = asdict(issue)
        yield json.dumps(issue)


def gh_security_issues() -> Generator[tuple[str, str]]:
    """
    Yields issue-id, cve-id pairs for all (closed, open) issues associated with CVEs

    Return:
        A generator which yields tuples of (id,title).

    Raises:
        subprocess.CalledProcessError: If the underlying command fails.
    """
    # fmt: off
    command = [
        "gh", "issue", "list",
        "--label", "security",
        "--search", "CVE",
        "--json", "id,title",
        "--limit", "1000",
    ]
    # fmt: on
    try:
        result = subprocess.run(
            command, check=True, capture_output=True
        )  # nosec: B603 - fixed gh CLI command is constructed internally
    except FileNotFoundError as ex:
        msg = "Command 'gh' not found. Please make sure you have installed the github cli."
        raise FileNotFoundError(msg) from ex
    except subprocess.CalledProcessError as ex:
        stderr(f"{ex}")
        raise ex

    cve_pattern = re.compile(r"CVE-\d{4}-\d{4,7}")
    issues = json.loads(result.stdout.decode("utf-8"))
    issues = (
        (issue["id"], cve_pattern.search(issue["title"]).group())  # type: ignore
        for issue in issues
        if cve_pattern.search(issue["title"])
    )
    return issues


def from_maven(report: str) -> Iterable[Issue]:
    # Note: Consider adding warnings if there is the same cve with multiple coordinates
    report = json.loads(report)
    dependencies = report.get("vulnerable", {})  # type: ignore
    for dependency_name, dependency in dependencies.items():  # type: ignore
        for v in dependency["vulnerabilities"]:  # type: ignore
            references = [v["reference"]] + v["externalReferences"]
            yield Issue(
                cve=v["cve"],
                cwe=v["cwe"],
                description=v["description"],
                coordinates=dependency_name,
                references=tuple(references),
            )


def identify_pypi_references(references: list[str]) -> tuple[list[str], list[str]]:
    # This import must be inside a function scope to prevent errors for
    # non-Python projects.
    from exasol.toolbox.util.dependencies.audit import VulnerabilitySource

    refs: dict = {k: [] for k in VulnerabilitySource}
    for reference in references:
        if source := VulnerabilitySource.from_prefix(reference.upper()):
            refs[source].append(reference)
    return (
        refs[VulnerabilitySource.CVE],
        refs[VulnerabilitySource.CWE],
    )


def from_pip_audit(report: str) -> Iterable[Issue]:
    """
    Transforms the JSON output from `nox -s dependency:audit` into an iterable of
    `security.Issue` objects.

    This does not gracefully handle scenarios where:
     - a CVE is not initially associated with the vulnerability; however, the assumption
     is that such vulnerabilities will later be associated with a CVE.
     - the same vulnerability ID (CVE, PYSEC, GHSA, etc.) is present across
     multiple coordinates.

    Input as string:
        [
          {
            "name": "jinja2",
            "version": "3.1.5",
            "refs": [
              "GHSA-cpwx-vrp4-4pq7",
              "CVE-2025-27516"
            ],
            "description": "An oversight ..."
            "coordinates": "jinja2:3.1.5",
            "references": [
              "https://github.com/advisories/GHSA-cpwx-vrp4-4pq7",
              "https://nvd.nist.gov/vuln/detail/CVE-2025-27516"
            ]
          }
        ]


    Args:
        report:
            the JSON output of `nox -s dependency:audit` provided as a str
    """
    vulnerabilities = json.loads(report)

    for vulnerability in vulnerabilities:
        cves, cwes = identify_pypi_references(
            references=vulnerability["refs"],
        )
        if cves:
            yield Issue(
                cve=min(cves),
                cwe="None" if not cwes else ", ".join(cwes),
                description=vulnerability["description"],
                coordinates=vulnerability["coordinates"],
                references=tuple(vulnerability["references"]),
            )


def security_issue_title(issue: Issue) -> str:
    return f"{issue.cve}: {issue.coordinates}"


def security_issue_body(issue: Issue) -> str:
    def as_markdown_listing(elements: Iterable[str]):
        return "\n".join(f"- {element}" for element in elements)

    body = cleandoc("""
        ## Summary
        {description}

        CVE: {cve}
        CWE: {cwe}

        ## References
        {references}
        """)
    return body.format(
        cve=issue.cve,
        cwe=issue.cwe,
        description=issue.description,
        references=as_markdown_listing(issue.references),
    )


def create_security_issue(issue: Issue, project: str | None = None) -> tuple[str, str]:
    # fmt: off
    command = [
        "gh", "issue", "create",
        "--label", "security",
        "--title", security_issue_title(issue),
        "--body", security_issue_body(issue),
    ]
    if project:
        command.extend(['--project', project])
    # fmt: on
    try:
        result = subprocess.run(
            command, check=True, capture_output=True
        )  # nosec: B603 - fixed gh CLI command is constructed internally
    except FileNotFoundError as ex:
        msg = "Command 'gh' not found. Please make sure you have installed the github cli."
        raise FileNotFoundError(msg) from ex
    except subprocess.CalledProcessError as ex:
        stderr(f"{ex}")
        raise ex

    std_err = result.stderr.decode("utf-8")
    std_out = result.stdout.decode("utf-8")

    return std_err, std_out


CLI = typer.Typer()


class Format(str, Enum):
    Maven = "maven"
    PipAudit = "pip-audit"


class Filter(str, Enum):
    GitHubIssues = "github-issues"
    PassThrough = "pass-through"


def format_jsonl(issue_url: str, issue: Issue) -> str:
    issue_json = asdict(issue)
    issue_json["issue_url"] = issue_url.strip()
    return json.dumps(issue_json)


if __name__ == "__main__":
    CLI()
