"""This module contains security related CLI tools and code"""

from __future__ import annotations

import json
import sys
from collections.abc import (
    Generator,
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


CLI = typer.Typer()

if __name__ == "__main__":
    CLI()
