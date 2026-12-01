"""This module contains security related CLI tools and code"""

from __future__ import annotations

import json
import sys
from collections.abc import (
    Generator,
    Iterable,
)
from dataclasses import (
    asdict,
    dataclass,
)
from functools import partial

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


CLI = typer.Typer()

if __name__ == "__main__":
    CLI()
