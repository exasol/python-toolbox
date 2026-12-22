from collections.abc import Iterable
from pathlib import Path
from unittest.mock import Mock

import pytest
from pydantic import computed_field
from pydantic_core._pydantic_core import ValidationError

from exasol.toolbox.config import (
    DEFAULT_EXCLUDED_PATHS,
    BaseConfig,
    DependencyManager,
    minimum_declared_version,
    valid_version_string,
    warnings,
)
from exasol.toolbox.nox.plugin import hookimpl
from exasol.toolbox.util.version import Version


def expand_paths(config: BaseConfig, dirnames: Iterable[str]) -> tuple[Path, ...]:
    """
    Interpret the directory names relative to the current project's
    root_path and return a tuple of Path instances.
    """
    return tuple(sorted(config.root_path / d for d in dirnames))


class TestBaseConfig:
    @staticmethod
    def test_works_as_defined(tmp_path, test_project_config_factory):
        config = test_project_config_factory()

        root_path = config.root_path
        config_dump = config.model_dump()
        workflow_header = config_dump["github_template_dict"].pop("workflow_header")
        assert workflow_header == "# Generated and maintained by the exasol-toolbox."
        assert config_dump == {
            "add_to_excluded_python_paths": (),
            "create_major_version_tags": False,
            "dependency_manager": {"name": "poetry", "version": "2.3.0"},
            "documentation_path": root_path / "doc",
            "has_documentation": True,
            "agent_skills_path": root_path / ".agents" / "skills",
            "exasol_versions": ("8.29.13", "2025.1.11", "2026.1.0"),
            "excluded_python_paths": expand_paths(config, DEFAULT_EXCLUDED_PATHS),
            "github_workflow_directory": tmp_path / ".github" / "workflows",
            "github_workflow_patcher_yaml": None,
            "github_template_dict": {
                "custom_workflows": {
                    "cd-extension": {
                        "exists": False,
                        "secrets": (),
                        "permissions": {},
                    },
                    "fast-tests-extension": {
                        "exists": False,
                        "secrets": (),
                        "permissions": {},
                    },
                    "merge-gate-extension": {
                        "exists": False,
                        "secrets": (),
                        "permissions": {},
                    },
                    "slow-checks": {
                        "exists": False,
                        "secrets": (),
                        "permissions": {},
                    },
                    "merge-gate": {
                        "exists": True,
                        "secrets": ("SONAR_TOKEN",),
                        "permissions": {"contents": "read"},
                    },
                },
                "dependency_manager_version": "2.3.0",
                "docs_python_version": "3.13",
                "has_documentation": True,
                "minimum_python_version": "3.11",
                "os_version": "ubuntu-26.04",
                "python_versions": (
                    "3.11",
                    "3.12",
                    "3.13",
                    "3.14",
                ),
                "sonar_token_name": "SONAR_TOKEN",
            },
            "docs_python_version": "3.13",
            "minimum_exasol_version": "8.29.13",
            "minimum_python_version": "3.11",
            "minimum_python_version_compact": "311",
            "os_version": "ubuntu-26.04",
            "sonar_token_name": "SONAR_TOKEN",
            "plugins_for_nox_sessions": (),
            "project_name": "test",
            "python_versions": ("3.11", "3.12", "3.13", "3.14"),
            "pyupgrade_argument": ("--py311-plus",),
            "root_path": root_path,
            "sonar_code_path": Path("exasol/test"),
            "source_code_path": root_path / "exasol" / "test",
            "zizmor_config_path": root_path / ".zizmor.yml",
        }

    @staticmethod
    @pytest.mark.parametrize(
        "wrong_input,expected_message",
        [
            pytest.param(
                {"python_versions": []},
                "at least 1 item",
                id="python_versions_empty",
            ),
            pytest.param(
                {"python_versions": ["1.2.3.1"]},
                "Version has an invalid format",
                id="python_versions",
            ),
            pytest.param(
                {"exasol_versions": ["1.2.3.1"]},
                "Version has an invalid format",
                id="exasol_versions",
            ),
        ],
    )
    def test_raises_exception_when_incorrect_modification(
        wrong_input: dict, expected_message: str
    ):
        with pytest.raises(ValidationError, match=expected_message):
            BaseConfig(**wrong_input)


class TestValidVersionString:
    @staticmethod
    def test_work_as_expected():
        version_string = "1.2.3"
        result = valid_version_string(version_string=version_string)
        assert result == version_string

    @staticmethod
    def test_raises_exception_when_not_valid():
        with pytest.raises(ValueError):
            valid_version_string("$.2.3")


class BaseConfigExpansion(BaseConfig):
    expansion1: str = "test1"


class AlternateSonarConfig(BaseConfig):
    @computed_field  # type: ignore[misc]
    @property
    def sonar_token_name(self) -> str:
        return "SONAR_ANOTHER_TOKEN"


def test_expansion_validation_fails_for_invalid_version():
    with pytest.raises(ValueError):
        BaseConfigExpansion(python_versions=("1.f.0",))


class TestOsVersion:
    @staticmethod
    @pytest.mark.parametrize("os_version", ["ubuntu-24.04", "ubuntu-20.10"])
    def test_works_as_expected(test_project_config_factory, os_version):
        test_project_config_factory(os_version=os_version)

    @staticmethod
    @pytest.mark.parametrize("os_version", ["ubunt-24.04", "windows-2025", "macos-15"])
    def test_fails_when_pattern_not_matched(test_project_config_factory, os_version):
        with pytest.raises(ValidationError) as ex:
            test_project_config_factory(os_version=os_version)
        assert "String should match pattern '^ubuntu-.*'" in str(ex)


def test_minimum_python_version(test_project_config_factory):
    conf = test_project_config_factory(python_versions=("5.5.5", "1.10", "9.9.9"))
    assert conf.minimum_python_version == "1.10"


@pytest.mark.parametrize(
    "minimum_python_version,expected",
    [("3.9", "39"), ("3.12", "312"), ("3.15", "315")],
)
def test_minimum_python_version_compact(
    test_project_config_factory, minimum_python_version, expected
):
    conf = test_project_config_factory(python_versions=(minimum_python_version,))
    assert conf.minimum_python_version_compact == expected


@pytest.mark.parametrize(
    "declared_versions,expected",
    [
        pytest.param(("3.11", "3.10", "3.12"), "3.10", id="python"),
        pytest.param(("2025.1.8", "8.29.13", "9.9.9"), "8.29.13", id="exasol"),
    ],
)
def test_minimum_declared_version(declared_versions, expected):
    assert minimum_declared_version(declared_versions) == expected


def test_minimum_exasol_version(test_project_config_factory):
    conf = test_project_config_factory(exasol_versions=("2025.1.8", "8.29.13", "9.9.9"))
    assert conf.minimum_exasol_version == "8.29.13"


def test_minimum_exasol_version_when_empty(test_project_config_factory):
    conf = test_project_config_factory(exasol_versions=())
    assert conf.minimum_exasol_version is None


def test_sonar_token_name_can_be_overridden(tmp_path):
    config = AlternateSonarConfig(project_name="test", root_path=tmp_path)

    assert config.sonar_token_name == "SONAR_ANOTHER_TOKEN"
    assert config.github_template_dict.sonar_token_name == "SONAR_ANOTHER_TOKEN"


@pytest.mark.parametrize("minimum_python_version", ["3.10", "3.10.5"])
def test_pyupgrade_argument(test_project_config_factory, minimum_python_version):
    conf = test_project_config_factory(
        python_versions=("3.11", minimum_python_version, "3.12")
    )
    assert conf.pyupgrade_argument == ("--py310-plus",)


@pytest.mark.parametrize(
    "add_to_excluded_python_paths,expected",
    [
        pytest.param((), tuple(DEFAULT_EXCLUDED_PATHS), id="no_additions"),
        pytest.param(
            (next(iter(DEFAULT_EXCLUDED_PATHS)),),
            tuple(DEFAULT_EXCLUDED_PATHS),
            id="duplicate_addition",
        ),
        pytest.param(
            ("dummy",), tuple(DEFAULT_EXCLUDED_PATHS) + ("dummy",), id="add_a_new_entry"
        ),
    ],
)
def test_excluded_python_paths(
    test_project_config_factory, add_to_excluded_python_paths, expected
):
    conf = test_project_config_factory(
        add_to_excluded_python_paths=add_to_excluded_python_paths
    )
    expected_excluded_paths = expand_paths(conf, expected)
    assert sorted(conf.excluded_python_paths) == sorted(expected_excluded_paths)


class WithHook:
    @hookimpl
    def prepare_release_update_version(self, session, config, version: Version) -> None:
        print("This is a simple, silly hook.")


class WithNotSpecifiedHook:
    @hookimpl
    def not_specified_anywhere(self, session, config, version: Version) -> None:
        print("This is not a properly prepared hook.")


class WithoutHook:
    def prepare_release_update_version(self, session, config, version: Version) -> None:
        print("This is not a properly prepared hook.")


class TestPlugins:
    @staticmethod
    def test_works_when_empty(test_project_config_factory):
        test_project_config_factory(plugins_for_nox_sessions=())

    @staticmethod
    def test_works_for_hook(test_project_config_factory, capsys):
        test_project_config_factory(plugins_for_nox_sessions=(WithHook,))

    @staticmethod
    def test_raises_exception_method_with_hook_not_specified(
        test_project_config_factory,
    ):
        with pytest.raises(ValidationError) as ex:
            test_project_config_factory(
                plugins_for_nox_sessions=(WithNotSpecifiedHook,)
            )
        assert "1 method(s) were decorated with `@hookimpl`, but" in str(ex.value)
        assert "('not_specified_anywhere',)" in str(ex.value)

    @staticmethod
    def test_raises_exception_without_hook(test_project_config_factory):
        with pytest.raises(ValidationError) as ex:
            test_project_config_factory(plugins_for_nox_sessions=(WithoutHook,))
        assert "No methods in `WithoutHook`" in str(ex.value)


class TestDependencyManager:
    @staticmethod
    @pytest.mark.parametrize(
        "version, expected_warning",
        [
            ("2.1.4", None),
            ("2.3.0", None),
            ("2.9.9", "Poetry version exceeds last tested version"),
        ],
    )
    def test_works_as_expected(version, expected_warning, monkeypatch):
        monkeypatch.setattr(warnings, "warn", Mock())
        DependencyManager(name="poetry", version=version)
        if expected_warning:
            assert expected_warning in warnings.warn.call_args.args[0]

    @staticmethod
    def test_raises_exception_when_not_supported_name():
        with pytest.raises(ValidationError) as ex:
            DependencyManager(name="uv", version="2.3.0")
        assert "Input should be 'poetry'" in str(ex.value)

    @staticmethod
    def test_raises_exception_when_version_too_high():
        with pytest.raises(ValidationError) as ex:
            DependencyManager(name="poetry", version="3.1.0")
        assert "Poetry version must be <" in str(ex.value)

    @staticmethod
    def test_raises_exception_when_version_too_low():
        with pytest.raises(ValidationError) as ex:
            DependencyManager(name="poetry", version="2.1.0")
        assert "Poetry version must be >=" in str(ex.value)

    @staticmethod
    def test_gives_warning_when_in_ok_range_but_above_last_tested(capsys):
        with pytest.warns(
            UserWarning, match="Poetry version exceeds last tested version"
        ):
            DependencyManager(name="poetry", version="2.4.0")


class TestDocsPythonVersion:
    @staticmethod
    @pytest.mark.parametrize(
        "python_versions, expected",
        [
            (("3.11", "3.13", "3.14"), "3.13"),
            (("3.14", "3.11"), "3.14"),
        ],
    )
    def test_works_as_expected(test_project_config_factory, python_versions, expected):
        conf = test_project_config_factory(python_versions=python_versions)

        assert conf.docs_python_version == expected

    @staticmethod
    def test_raises_without_supported_version(test_project_config_factory):
        conf = test_project_config_factory(python_versions=("3.11", "3.12"))

        with pytest.raises(ValueError, match="requires Python 3.13 or later"):
            _ = conf.docs_python_version
