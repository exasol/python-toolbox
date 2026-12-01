import json
import subprocess
from inspect import cleandoc

import pytest

from exasol.toolbox.util.dependencies.audit import (
    PipAuditEntry,
    Vulnerability,
)


@pytest.fixture(scope="session")
def poetry_path() -> str:
    result = subprocess.run(
        ["which", "poetry"], capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


class SampleVulnerability:
    package_name = "jinja2"
    version = "3.1.5"
    fix_version = "3.1.6"
    vulnerability_id = "GHSA-cpwx-vrp4-4pq7"
    cve_id = "CVE-2025-27516"
    description = cleandoc(
        """An oversight in how the Jinja sandboxed environment interacts with the
        `|attr` filter allows an attacker that controls the content of a template
        to execute arbitrary Python code."""
    )

    @property
    def pip_audit_vuln_entry(self) -> PipAuditEntry:
        return {
            "id": self.cve_id,
            "fix_versions": [self.fix_version],
            "aliases": [self.vulnerability_id],
            "description": self.description,
        }

    @property
    def pip_audit_json(self) -> str:
        return json.dumps(
            {
                "dependencies": [
                    {
                        "name": self.package_name,
                        "version": self.version,
                        "vulns": [self.pip_audit_vuln_entry],
                    }
                ]
            }
        )

    @property
    def report_json(self) -> str:
        report_json = {
            "name": self.package_name,
            "version": self.version,
            "vulnerability": self.cve_id,
            "fix_versions": [self.fix_version],
        }
        return json.dumps([report_json], indent=2)

    @property
    def vulnerability(self) -> Vulnerability:
        return Vulnerability.from_audit_entry(
            package_name=self.package_name,
            version=self.version,
            vuln_entry=self.pip_audit_vuln_entry,
        )

    @property
    def nox_dependencies_audit(self) -> str:
        return json.dumps([self.security_issue_entry], indent=2) + "\n"

    @property
    def security_issue_entry(self) -> PipAuditEntry:
        return {
            "name": self.package_name,
            "version": self.version,
            "refs": [self.cve_id, self.vulnerability_id],
            "description": self.description,
            "coordinates": f"{self.package_name}:{self.version}",
            "references": (
                f"https://nvd.nist.gov/vuln/detail/{self.cve_id}",
                f"https://github.com/advisories/{self.vulnerability_id}",
            ),
        }


@pytest.fixture(scope="session")
def sample_vulnerability() -> SampleVulnerability:
    return SampleVulnerability()
