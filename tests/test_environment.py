########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261203
# Description:         Tests for environment configuration functionality.
#
########################################################################

"""Tests for environment selection and configuration resolution."""

import pytest

from data_engineering_core.environment import (
    resolve_environment,
    resolve_environment_config,
)


@pytest.fixture
def config_directory(tmp_path):
    """Create a standard environment configuration directory."""

    for environment in ("dev", "prod", "qa"):
        config_file = tmp_path / f"{environment}.json"
        config_file.write_text("{}", encoding="utf-8")

    return tmp_path


class TestResolveEnvironment:
    """Tests for explicit environment selection."""

    def test_development_environment(self):
        assert resolve_environment("dev", ["dev", "prod"]) == "dev"

    def test_production_environment(self):
        assert resolve_environment("prod", ["dev", "prod"]) == "prod"

    def test_custom_environment(self):
        assert resolve_environment("qa", ["qa", "staging"]) == "qa"

    def test_unknown_environment(self):
        with pytest.raises(ValueError, match="Unknown environment"):
            resolve_environment("unknown", ["dev", "prod"])

    def test_missing_environment(self):
        with pytest.raises(ValueError, match="explicitly selected"):
            resolve_environment(None, ["dev", "prod"])

    def test_empty_environment(self):
        with pytest.raises(ValueError, match="explicitly selected"):
            resolve_environment("", ["dev", "prod"])

    def test_whitespace_environment(self):
        with pytest.raises(ValueError, match="explicitly selected"):
            resolve_environment(" ", ["dev", "prod"])

    def test_tab_environment(self):
        with pytest.raises(ValueError, match="explicitly selected"):
            resolve_environment("\t", ["dev", "prod"])

    def test_no_available_environments(self):
        with pytest.raises(ValueError, match="Unknown environment"):
            resolve_environment("dev", [])


class TestResolveEnvironmentConfig:
    """Tests for environment configuration file resolution."""

    def test_development_config(self, config_directory):
        assert resolve_environment_config(
            "dev", config_directory
        ) == (config_directory / "dev.json").resolve()

    def test_production_config(self, config_directory):
        assert resolve_environment_config(
            "prod", config_directory
        ) == (config_directory / "prod.json").resolve()

    def test_custom_config(self, config_directory):
        assert resolve_environment_config(
            "qa", config_directory
        ) == (config_directory / "qa.json").resolve()

    def test_unknown_environment(self, config_directory):
        with pytest.raises(ValueError, match="Unknown environment"):
            resolve_environment_config("unknown", config_directory)

    def test_missing_directory(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            resolve_environment_config("dev", tmp_path / "missing")

    def test_missing_environment(self, config_directory):
        with pytest.raises(ValueError, match="explicitly selected"):
            resolve_environment_config(None, config_directory)

    def test_ignore_non_json_files(self, tmp_path):
        (tmp_path / "dev.txt").write_text("{}", encoding="utf-8")

        with pytest.raises(ValueError, match="Unknown environment"):
            resolve_environment_config("dev", tmp_path)

    def test_ignore_directories_named_json(self, tmp_path):
        (tmp_path / "dev.json").mkdir()

        with pytest.raises(ValueError, match="Unknown environment"):
            resolve_environment_config("dev", tmp_path)

    def test_reject_path_traversal(self, config_directory):
        external = config_directory.parent / "external.json"
        external.write_text("{}", encoding="utf-8")

        with pytest.raises(ValueError, match="Unknown environment"):
            resolve_environment_config("../external", config_directory)

    def test_reject_external_symlink(self, config_directory):
        external = config_directory.parent / "external.json"
        external.write_text("{}", encoding="utf-8")

        (config_directory / "external.json").symlink_to(external)

        with pytest.raises(ValueError, match="Unknown environment"):
            resolve_environment_config("external", config_directory)
