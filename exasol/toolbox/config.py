import inspect
import re
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import (
    Annotated,
    Any,
    Literal,
)

from packaging import version
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    field_validator,
)
from pydantic_core.core_schema import ValidationInfo

from exasol.toolbox.nox.plugin import (
    METHODS_SPECIFIED_FOR_HOOKS,
    PLUGIN_ATTR_NAME,
)
from exasol.toolbox.util.version import Version
from exasol.toolbox.util.workflows.render_yaml import GithubTemplateContext

WORKFLOW_HEADER_PREFIX = "# Generated and maintained by the exasol-toolbox."
WORKFLOW_HEADER_PATTERN = rf"\A{re.escape(WORKFLOW_HEADER_PREFIX)}\n"


def get_methods_with_hook_implementation(
    plugin_class: type[Any],
) -> tuple[tuple[str, Callable], ...]:
    """
    Get all methods from a plugin_class which were specified with a @hookimpl.
    """
    return tuple(
        (name, method)
        for name, method in inspect.getmembers(plugin_class, inspect.isroutine)
        if hasattr(method, PLUGIN_ATTR_NAME)
    )


def filter_not_specified_methods(
    methods: tuple[tuple[str, Callable], ...],
) -> tuple[str, ...]:
    """
    Filter methods which were specified with a @hookimpl but where not specified
    in ``exasol.toolbox.nox.plugins.NoxTasks``.
    """
    return tuple(name for name, _ in methods if name not in METHODS_SPECIFIED_FOR_HOOKS)


def validate_plugin_hook(plugin_class: type[Any]):
    """
    Validate methods in a class for at least one pluggy @hookimpl marker and verifies
    that this method is also specified in ``exasol.toolbox.nox.plugins.NoxTasks``.
    """
    methods_with_hook = get_methods_with_hook_implementation(plugin_class=plugin_class)

    if len(methods_with_hook) == 0:
        raise ValueError(
            f"No methods in `{plugin_class.__name__}` were found to be decorated"
            "with `@hookimpl`. The `@hookimpl` decorator indicates that this"
            "will be used with pluggy and used in specific nox sessions."
            "Without it, this class does not modify any nox sessions."
        )

    if not_specified_methods := filter_not_specified_methods(methods_with_hook):
        raise ValueError(
            f"{len(not_specified_methods)} method(s) were "
            "decorated with `@hookimpl`, but these methods were not "
            "specified in `exasol.toolbox.nox.plugins.NoxTasks`: "
            f"{not_specified_methods}. The `@hookimpl` decorator indicates "
            "that these methods will be used by pluggy to modify specific nox sessions."
            "If the method was not previously specified, then no nox sessions will"
            "be modified. The `@hookimpl` is only used by nox sessions provided by the"
            "pyexasol-toolbox and not ones created for just your project."
        )

    return plugin_class


def valid_version_string(version_string: str) -> str:
    Version.from_string(version_string)
    return version_string


def minimum_declared_version(versions: tuple[str, ...]) -> str:
    versioned = [Version.from_string(v) for v in versions]
    min_version = min(versioned)
    index_min_version = versioned.index(min_version)
    return versions[index_min_version]


ValidPluginHook = Annotated[type[Any], AfterValidator(validate_plugin_hook)]
ValidVersionStr = Annotated[str, AfterValidator(valid_version_string)]

"""
Minimum Python version required to build the documentation.
"""
DOCS_PYTHON_VERSION = "3.13"


DEFAULT_EXCLUDED_PATHS = {
    ".eggs",
    ".html-documentation",
    ".poetry",
    ".sonar",
    ".venv",
    "dist",
    "venv",
}
"""
Default paths ignored by :meth:`BaseConfig.excluded_python_paths`.
"""


class DependencyManager(BaseModel):
    # Restricted to only allow "poetry" at the moment
    name: Literal["poetry"]
    version: ValidVersionStr

    @field_validator("version")
    @classmethod
    def check_minimum_version(cls, v: str, info: ValidationInfo) -> str:
        tool = info.data.get("name")
        if tool == "poetry":
            prefix = "Poetry version "
            if version.parse(v) < (min_version := version.parse("2.1.4")):
                raise ValueError(prefix + f"must be >= {min_version}")
            elif version.parse(v) >= (max_version := version.parse("3.0.0")):
                raise ValueError(prefix + f"must be < {max_version}")
            elif version.parse(v) > (current_version := version.parse("2.3.0")):
                warnings.warn(prefix + f"exceeds last tested version {current_version}")
        return v


class BaseConfig(BaseModel):
    """
    Basic configuration for projects using the PTB

    This configuration class defines the necessary attributes for using the PTB's
    various nox sessions and GitHub CI workflows. Defaults are provided via the
    attributes, which makes it easy for a specific project to modify these values
    as needed. There are properties provided which automate some configuration aspects
    so that the project-specific modifications are reduced.

    pydantic has been used so that altered attributes are quickly validated.
    This allows for immediate feedback, instead of waiting for various failed CI
    runs.
    """

    project_name: str = Field(description="Name of the project")
    root_path: Path = Field(description="Root directory of the project")
    python_versions: tuple[ValidVersionStr, ...] = Field(
        default=("3.11", "3.12", "3.13", "3.14"),
        min_length=1,
        description="Python versions to use in running CI workflows",
    )
    exasol_versions: tuple[ValidVersionStr, ...] = Field(
        default=("8.29.13", "2025.1.11", "2026.1.0"),
        description="Exasol versions to use in running CI workflows for integration tests using the DB",
    )
    create_major_version_tags: bool = Field(
        default=False,
        description="If true, creates also the major version tags (v*) automatically",
    )
    add_to_excluded_python_paths: tuple[str | Path, ...] = Field(
        default=(),
        description="""
        Extends the default set of paths to be ignored by the
        PTB, defined in ``DEFAULT_EXCLUDED_PATHS``, see ``excluded_python_paths``.
        """,
    )
    """
    Extends the default set of paths to be ignored by the PTB, defined in
    :data:`DEFAULT_EXCLUDED_PATHS`.
    """
    plugins_for_nox_sessions: tuple[ValidPluginHook, ...] = Field(
        default=(),
        description="""
        This is used to provide hooks to extend one or more of the Nox sessions provided
        by the python-toolbox. As described on the plugins pages:\n\n
        * https://exasol.github.io/python-toolbox/main/user_guide/customization.html#plugins
        * https://exasol.github.io/python-toolbox/main/developer_guide/plugins.html

        possible plugin options are defined in ``exasol.toolbox.nox.plugins.NoxTasks``.
        """,
    )
    dependency_manager: DependencyManager = Field(
        default=DependencyManager(name="poetry", version="2.3.0"),
        description="""
        This is used to define which dependency manager is used to install dependencies
        in the CI. For more details on which PTB version pairs with which
        dependency manager, see:\n\n
        * https://exasol.github.io/python-toolbox/main/user_guide/dependencies.html
        """,
    )
    os_version: str = Field(
        default="ubuntu-26.04",
        pattern=r"^ubuntu-.*",
        description="""
        This is used to set the OS-runner in the GitHub workflows that are
        provided as templates from the PTB. Currently, only ubuntu-based runners
        are supported.
        """,
    )

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    @computed_field  # type: ignore[misc]
    @property
    def has_documentation(self) -> bool:
        """
        Indicates that the project serves Sphinx-based documentation. With a few
        exceptions, this should be the case for most projects.
        """
        return True

    @computed_field  # type: ignore[misc]
    @property
    def sonar_token_name(self) -> str:
        """
        GitHub secret name used by the Sonar step in `report.yml`.

        Projects can override this property if they use a different secret name.
        """
        return "SONAR_TOKEN"

    @computed_field  # type: ignore[misc]
    @property
    def documentation_path(self) -> Path:
        """
        Path where the documentation for the project is stored.
        """
        return self.root_path / "doc"

    @computed_field  # type: ignore[misc]
    @property
    def docs_python_version(self) -> str | None:
        """
        Python version used by the GitHub workflows to build the documentation,
        or ``None`` if the project has no documentation.

        Defaults to the lowest of the ``python_versions`` which is at least
        :data:`DOCS_PYTHON_VERSION`. Override this property to use another version.
        """
        if not self.has_documentation:
            return None
        required = version.parse(DOCS_PYTHON_VERSION)
        supported = tuple(
            v for v in self.python_versions if version.parse(v) >= required
        )
        if not supported:
            raise ValueError(
                f"Building the documentation requires Python {DOCS_PYTHON_VERSION} "
                f"or later, but python_versions is: {self.python_versions}"
            )
        return minimum_declared_version(supported)

    @computed_field  # type: ignore[misc]
    @property
    def minimum_python_version(self) -> str:
        """
        Minimum Python version declared from the ``python_versions`` list

        This is used in specific testing scenarios where it would be either
        costly to run the tests for all ``python_versions`` or we need a single metric.
        """
        return minimum_declared_version(self.python_versions)

    @computed_field  # type: ignore[misc]
    @property
    def minimum_python_version_compact(self) -> str:
        """Minimum Python major/minor version without a dot, such as 3.11 as 311."""
        major, minor, *_ = self.minimum_python_version.split(".")
        return f"{major}{minor}"

    @computed_field  # type: ignore[misc]
    @property
    def minimum_exasol_version(self) -> str | None:
        """
        Minimum Exasol version declared from the ``exasol_versions`` list.

        This is used in scenarios where a single baseline Exasol version is
        needed instead of iterating across the full configured matrix.
        """
        if len(self.exasol_versions) == 0:
            return None
        return minimum_declared_version(self.exasol_versions)

    @computed_field  # type: ignore[misc]
    @property
    def excluded_python_paths(self) -> tuple[Path, ...]:
        """
        For nox sessions as listed below, this property defines which
        paths to ignore below ``PROJECT_CONFIG.root_path``. By default ignores
        the paths in :data:`DEFAULT_EXCLUDED_PATHS`, incl. ``dist`` and
        ``.eggs``.  Additional paths can be configured with
        :meth:`BaseConfig.add_to_excluded_python_paths`.

        Affected nox sessions:
          - format:check
          - format:fix
          - lint:code
          - lint:security
          - lint:typing
        """
        excluded = DEFAULT_EXCLUDED_PATHS.union(set(self.add_to_excluded_python_paths))
        return tuple(self.root_path / p for p in sorted(excluded))

    @computed_field  # type: ignore[misc]
    @property
    def pyupgrade_argument(self) -> tuple[str, ...]:
        """
        Default argument to :func:`exasol.toolbox._format._pyupgrade`.

        It uses the minimum Python version to ensure compatibility with all supported
        versions of a project.
        """
        return (f"--py{self.minimum_python_version_compact}-plus",)

    @computed_field  # type: ignore[misc]
    @property
    def sonar_code_path(self) -> Path:
        """
        Relative path needed in Nox session ``sonar:check`` to create the coverage XML.
        """
        return self.source_code_path.relative_to(self.root_path)

    @computed_field  # type: ignore[misc]
    @property
    def source_code_path(self) -> Path:
        """
        Path to the source code of the project.
        """
        return self.root_path / "exasol" / self.project_name

    @computed_field  # type: ignore[misc]
    @property
    def agent_skills_path(self) -> Path:
        """Path where project-local agent skills are installed."""
        return self.root_path / ".agents" / "skills"

    @computed_field  # type: ignore[misc]
    @property
    def github_workflow_directory(self) -> Path:
        """
        Path to the GitHub workflow directory.
        """
        return self.root_path / ".github" / "workflows"

    @computed_field  # type: ignore[misc]
    @property
    def github_template_dict(self) -> GithubTemplateContext:
        """
        Dictionary of variables to dynamically render Jinja2 templates into valid YAML
        configurations.
        """
        from exasol.toolbox.util.workflows.custom_workflow_extractor import (
            CustomWorkflowExtractor,
        )

        custom_workflow_extractor = CustomWorkflowExtractor(
            github_workflow_directory=self.github_workflow_directory,
            sonar_token_name=self.sonar_token_name,
        )

        return GithubTemplateContext(
            custom_workflows=custom_workflow_extractor.build_custom_workflow_dict(),
            dependency_manager_version=self.dependency_manager.version,
            docs_python_version=self.docs_python_version,
            has_documentation=self.has_documentation,
            minimum_python_version=self.minimum_python_version,
            os_version=self.os_version,
            python_versions=self.python_versions,
            sonar_token_name=self.sonar_token_name,
            workflow_header=WORKFLOW_HEADER_PREFIX,
        )

    @computed_field  # type: ignore[misc]
    @property
    def github_workflow_patcher_yaml(self) -> Path | None:
        """
        For customizing the GitHub workflow templates provided by the PTB,
        a project can define a ``.workflow-patcher.yml`` file containing
        instructions to delete or modify jobs in the PTB template.
        Modification includes replacing and inserting steps.
        """
        workflow_patcher_yaml = self.root_path / ".workflow-patcher.yml"
        if workflow_patcher_yaml.is_file():
            return workflow_patcher_yaml
        return None

    @computed_field  # type: ignore[misc]
    @property
    def zizmor_config_path(self) -> Path:
        """
        Path where the zizmor configuration file for the project is stored.
        """
        return self.root_path / ".zizmor.yml"
