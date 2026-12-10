########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261208
# Description:         Tests for reusable configuration functionality.
#
########################################################################

"""Tests for configuration functionality."""

import json

import pytest

from data_engineering_core import configuration


class TestLoad:

    def test_load_configuration(self, tmp_path):
        path = tmp_path / "config.json"

        expected = {
            "catalog": "sandbox",
            "storage_root": "/Volumes/sandbox",
            "audit": {
                "enabled": False
            }
        }

        path.write_text(json.dumps(expected), encoding="utf-8")

        assert configuration.load(path) == expected

    def test_load_empty_configuration(self, tmp_path):
        path = tmp_path / "config.json"
        path.write_text('{}', encoding="utf-8")

        assert configuration.load(path) == {}

    def test_missing_configuration(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            configuration.load(tmp_path / "missing.json")

    def test_malformed_configuration(self, tmp_path):
        path = tmp_path / "config.json"
        path.write_text('{"catalog":', encoding="utf-8")

        with pytest.raises(json.JSONDecodeError):
            configuration.load(path)

    def test_reject_non_object_configuration(self, tmp_path):
        path = tmp_path / "config.json"
        path.write_text('[]', encoding="utf-8")

        with pytest.raises(ValueError, match="Expected a JSON object"):
            configuration.load(path)


class TestValidateProject:

    @pytest.fixture
    def valid_config(self):
        return {
            "name": "test_project",
            "directories": {
                "environments": "config/environments",
                "pipelines": "config/pipelines",
            },
        }

    def test_valid_minimal_project(self, valid_config):
        assert configuration.validate_project(valid_config) is None

    def test_valid_project_with_sql_directory(self, valid_config):
        valid_config["directories"]["sql"] = "sql"

        assert configuration.validate_project(valid_config) is None

    @pytest.mark.parametrize("property_name", ["name", "directories"])
    def test_missing_required_property(self, valid_config, property_name):
        del valid_config[property_name]

        with pytest.raises(
            ValueError, match=f"Missing required property: {property_name}"
        ):
            configuration.validate_project(valid_config)

    @pytest.mark.parametrize(
        "property_name, value",
        [
            ("name", 123),
            ("directories", []),
            ("description", False),
            ("defaults", []),
            ("logging", None),
            ("audit", "enabled"),
        ],
    )
    def test_invalid_property_type(
        self, valid_config, property_name, value
    ):
        valid_config[property_name] = value

        with pytest.raises(
            ValueError, match=f"Property {property_name} must be"
        ):
            configuration.validate_project(valid_config)

    def test_unknown_project_property(self, valid_config):
        valid_config["loging"] = {}

        with pytest.raises(ValueError, match="Unknown property: loging"):
            configuration.validate_project(valid_config)

    @pytest.mark.parametrize(
        "property_name", ["environments", "pipelines"]
    )
    def test_missing_required_directory(
        self, valid_config, property_name
    ):
        del valid_config["directories"][property_name]

        with pytest.raises(
            ValueError, match=f"Missing required property: {property_name}"
        ):
            configuration.validate_project(valid_config)

    @pytest.mark.parametrize(
        "property_name", ["environments", "pipelines", "sql"]
    )
    def test_invalid_directory_type(self, valid_config, property_name):
        valid_config["directories"][property_name] = None

        with pytest.raises(
            ValueError, match=f"Property {property_name} must be"
        ):
            configuration.validate_project(valid_config)

    def test_unknown_directory_property(self, valid_config):
        valid_config["directories"]["logs"] = "logs"

        with pytest.raises(ValueError, match="Unknown property: logs"):
            configuration.validate_project(valid_config)

    def test_reject_non_dictionary(self):
        with pytest.raises(
            ValueError, match="Configuration must be a dictionary"
        ):
            configuration.validate_project([])

    @pytest.mark.parametrize("value", ["", " ", "\t"])
    def test_reject_empty_project_name(self, valid_config, value):
        valid_config["name"] = value

        with pytest.raises(ValueError, match="Property name must not be empty"):
            configuration.validate_project(valid_config)

    @pytest.mark.parametrize(
        "directory", ["environments", "pipelines", "sql"]
    )
    def test_reject_empty_directory(self, valid_config, directory):
        valid_config["directories"][directory] = ""

        with pytest.raises(ValueError, match="must not be empty"):
            configuration.validate_project(valid_config)

    @pytest.mark.parametrize(
        "value",
        [
            "/config/environments",
            "C:/config/environments",
            "C:config/environments",
            r"\config\environments",
            r"\\server\config",
            "../config/environments",
            "config/../../environments",
            r"config\..\environments",
        ],
    )
    def test_reject_invalid_directory_path(self, valid_config, value):
        valid_config["directories"]["environments"] = value

        with pytest.raises(ValueError, match="must be a relative path"):
            configuration.validate_project(valid_config)

    @pytest.mark.parametrize(
        "value",
        [
            "environments",
            "config/environments",
            r"config\environments",
        ],
    )
    def test_accept_relative_directory_path(self, valid_config, value):
        valid_config["directories"]["environments"] = value

        assert configuration.validate_project(valid_config) is None

    def test_valid_logging_configuration(self, valid_config):
        valid_config["logging"] = {
            "level": "INFO",
            "console": False,
            "persistent": True,
            "levels": {
                "silver.staging": "DEBUG",
                "gold.wh": "WARNING",
            },
        }

        assert configuration.validate_project(valid_config) is None

    def test_valid_audit_configuration(self, valid_config):
        valid_config["audit"] = {
            "enabled": False,
            "persistent": True,
            "verify_destination": False,
            "metrics": {
                "total_weight": "SUM(weight)",
            },
        }

        assert configuration.validate_project(valid_config) is None

    @pytest.mark.parametrize("section", ["logging", "audit"])
    def test_accept_empty_settings(self, valid_config, section):
        valid_config[section] = {}

        assert configuration.validate_project(valid_config) is None

    @pytest.mark.parametrize("section", ["logging", "audit"])
    def test_reject_unknown_setting(self, valid_config, section):
        valid_config[section] = {"unknown": True}

        with pytest.raises(ValueError, match="Unknown property"):
            configuration.validate_project(valid_config)

    @pytest.mark.parametrize(
        "settings",
        [
            {"level": 10},
            {"level": ""},
            {"console": "true"},
            {"persistent": 1},
            {"levels": []},
            {"levels": {"": "DEBUG"}},
            {"levels": {"silver": 10}},
            {"levels": {"silver": " "}},
            {"levels": {"silver": None}},
        ],
    )
    def test_reject_invalid_logging(self, valid_config, settings):
        valid_config["logging"] = settings

        with pytest.raises(ValueError):
            configuration.validate_project(valid_config)

    @pytest.mark.parametrize(
        "settings",
        [
            {"enabled": "true"},
            {"persistent": 1},
            {"verify_destination": None},
            {"metrics": []},
            {"metrics": {"": "SUM(weight)"}},
            {"metrics": {"total": 123}},
            {"metrics": {"total": ""}},
            {"metrics": {"total": None}},
        ],
    )
    def test_reject_invalid_audit(self, valid_config, settings):
        valid_config["audit"] = settings

        with pytest.raises(ValueError):
            configuration.validate_project(valid_config)

    def test_valid_processing_defaults(self, valid_config):
        valid_config["defaults"] = {
            "read": {
                "options": {
                    "header": False,
                    "maxRecordsPerFile": 0,
                },
                "formats": {
                    "csv": {
                        "options": {"delimiter": ","},
                    },
                },
            },
            "write": {
                "mode": "overwrite",
                "partitionBy": ["year", "month"],
            },
        }

        assert configuration.validate_project(valid_config) is None

    def test_accept_native_extensions(self, valid_config):
        valid_config["defaults"] = {
            "read": {
                "formats": {
                    "custom_format": {
                        "customParameter": "value",
                        "options": {"customOption": True},
                    },
                },
            },
        }

        assert configuration.validate_project(valid_config) is None

    @pytest.mark.parametrize(
        "settings",
        [
            {},
            {"read": {}},
            {"write": {}},
            {"read": {"formats": {}}},
            {"read": {"options": {}}},
            {"write": {"partitionBy": []}},
        ],
    )
    def test_accept_empty_defaults(self, valid_config, settings):
        valid_config["defaults"] = settings

        assert configuration.validate_project(valid_config) is None

    @pytest.mark.parametrize(
        "settings",
        [
            {"unknown": {}},
            {"read": []},
            {"write": None},
            {"read": {"options": []}},
            {"read": {"formats": []}},
            {"read": {"formats": {"csv": []}}},
            {"read": {"formats": {"": {}}}},
            {"read": {"formats": {"csv": {"options": []}}}},
        ],
    )
    def test_reject_invalid_defaults(self, valid_config, settings):
        valid_config["defaults"] = settings

        with pytest.raises(ValueError):
            configuration.validate_project(valid_config)

    @pytest.mark.parametrize(
        "settings",
        [
            {"write": {"mode": None}},
            {"read": {"options": {"header": None}}},
            {"write": {"partitionBy": ["year", None]}},
            {"read": {"formats": {"csv": None}}},
            {
                "read": {
                    "formats": {
                        "csv": {"options": {"delimiter": None}},
                    },
                },
            },
        ],
    )
    def test_reject_null_defaults(self, valid_config, settings):
        valid_config["defaults"] = settings

        with pytest.raises(ValueError, match="must not be null"):
            configuration.validate_project(valid_config)

    def test_reject_nested_formats(self, valid_config):
        valid_config["defaults"] = {
            "read": {
                "formats": {
                    "csv": {
                        "formats": {"json": {}},
                    },
                },
            },
        }

        with pytest.raises(ValueError, match="Nested formats"):
            configuration.validate_project(valid_config)

    def test_accept_inherited_operation_attributes(self, valid_config):
        valid_config["defaults"] = {
            "read": {
                "type": "file",
                "location": "bronze/source_files",
                "format": "csv",
            },
            "write": {
                "type": "table",
                "source": "measurements",
                "location": "silver.measurements",
            },
        }

        assert configuration.validate_project(valid_config) is None


class TestValidateEnvironment:

    @pytest.fixture
    def valid_config(self):
        return {
            "catalog": "test_catalog",
            "storage_root": "/Volumes/test_catalog",
        }

    def test_valid_minimal_environment(self, valid_config):
        assert configuration.validate_environment(valid_config) is None

    def test_valid_complete_environment(self, valid_config):
        valid_config.update({
            "operations": {
                "logs": "operations/logs",
                "audits": "operations/audits",
                "errors": "operations/errors",
                "executions": "operations/executions",
                "provenance": "operations/provenance",
                "quality": "operations/quality",
            },
            "defaults": {"write": {"mode": "append"}},
            "logging": {"persistent": True},
            "audit": {"persistent": True},
        })

        assert configuration.validate_environment(valid_config) is None

    @pytest.mark.parametrize("name", ["catalog", "storage_root"])
    def test_missing_required_property(self, valid_config, name):
        del valid_config[name]

        with pytest.raises(ValueError, match="Missing required property"):
            configuration.validate_environment(valid_config)

    @pytest.mark.parametrize("name", ["catalog", "storage_root"])
    @pytest.mark.parametrize("value", ["", " ", None, 123])
    def test_invalid_required_property(self, valid_config, name, value):
        valid_config[name] = value

        with pytest.raises(ValueError):
            configuration.validate_environment(valid_config)

    def test_unknown_property(self, valid_config):
        valid_config["environment"] = "dev"

        with pytest.raises(ValueError, match="Unknown property"):
            configuration.validate_environment(valid_config)

    def test_empty_operations(self, valid_config):
        valid_config["operations"] = {}

        assert configuration.validate_environment(valid_config) is None

    @pytest.mark.parametrize(
        "operations",
        [
            [],
            None,
            {"unknown": "operations/unknown"},
            {"logs": ""},
            {"logs": None},
            {"logs": 123},
            {"logs": "/operations/logs"},
            {"logs": "../operations/logs"},
            {"logs": "s3://other-bucket/logs"},
        ],
    )
    def test_invalid_operations(self, valid_config, operations):
        valid_config["operations"] = operations

        with pytest.raises(ValueError):
            configuration.validate_environment(valid_config)

    @pytest.mark.parametrize(
        "name, value",
        [
            ("defaults", {"unknown": {}}),
            ("logging", {"console": "true"}),
            ("audit", {"enabled": "true"}),
        ],
    )
    def test_invalid_overrides(self, valid_config, name, value):
        valid_config[name] = value

        with pytest.raises(ValueError):
            configuration.validate_environment(valid_config)

    def test_remote_storage_root(self, valid_config):
        valid_config["storage_root"] = "s3://test-bucket"

        assert configuration.validate_environment(valid_config) is None

class TestValidatePipeline:

    @pytest.fixture
    def valid_config(self):
        return {
            "name": "silver.standardize_measurements",
            "manipulate": [
                {"sql": "sql/silver/standardize_measurements.sql"},
            ],
        }

    def test_valid_pipeline(self, valid_config):
        assert configuration.validate_pipeline(valid_config) is None

    def test_missing_name(self, valid_config):
        del valid_config["name"]

        with pytest.raises(ValueError, match="Missing required property"):
            configuration.validate_pipeline(valid_config)

    @pytest.mark.parametrize("name", ["", " ", None, 123])
    def test_invalid_name(self, valid_config, name):
        valid_config["name"] = name

        with pytest.raises(ValueError):
            configuration.validate_pipeline(valid_config)

    def test_unknown_property(self, valid_config):
        valid_config["environment"] = "prod"

        with pytest.raises(ValueError, match="Unknown property"):
            configuration.validate_pipeline(valid_config)

    @pytest.mark.parametrize(
        "sections",
        [
            {},
            {"in": {}},
            {"manipulate": []},
            {"out": {}},
            {"in": {}, "manipulate": [], "out": {}},
        ],
    )
    def test_reject_no_operations(self, sections):
        config = {"name": "test_pipeline", **sections}

        with pytest.raises(ValueError, match="at least one"):
            configuration.validate_pipeline(config)

    @pytest.mark.parametrize(
        "sections",
        [
            {"in": {"measurements": {}}},
            {"manipulate": [{"sql": "sql/test.sql"}]},
            {"out": {"measurements": {}}},
        ],
    )
    def test_independent_processing_sections(self, sections):
        config = {"name": "test_pipeline", **sections}

        assert configuration.validate_pipeline(config) is None

    @pytest.mark.parametrize(
        "name, value",
        [
            ("description", 123),
            ("in", []),
            ("manipulate", {}),
            ("out", []),
            ("in", None),
            ("manipulate", None),
            ("out", None),
            ("defaults", {"unknown": {}}),
            ("logging", {"console": "true"}),
            ("audit", {"enabled": "true"}),
        ],
    )
    def test_invalid_properties(self, valid_config, name, value):
        valid_config[name] = value

        with pytest.raises(ValueError):
            configuration.validate_pipeline(valid_config)

    def test_accept_empty_optional_sections(self, valid_config):
        valid_config.update({
            "in": {},
            "out": {},
            "defaults": {},
            "logging": {},
            "audit": {},
        })

        assert configuration.validate_pipeline(valid_config) is None

    @pytest.mark.parametrize(
        "definition",
        [
            {},
            {"type": "table", "location": "bronze.measurements"},
            {
                "type": "file",
                "location": "bronze/measurements.csv",
                "format": "csv",
                "options": {"header": True},
                "schema": "weight DOUBLE",
            },
            {"audit": {"enabled": False}},
            {"customSparkParameter": True},
        ],
    )
    def test_valid_input_definition(self, definition):
        config = {
            "name": "test_pipeline",
            "in": {"measurements": definition},
        }

        assert configuration.validate_pipeline(config) is None

    @pytest.mark.parametrize(
        "definition",
        [
            [],
            None,
            {"type": "unknown"},
            {"type": 123},
            {"type": ""},
            {"location": ""},
            {"location": 123},
            {"format": ""},
            {"format": 123},
            {"options": []},
            {"options": {"header": None}},
            {"audit": {"enabled": "true"}},
            {"audit": []},
        ],
    )
    def test_invalid_input_definition(self, definition):
        config = {
            "name": "test_pipeline",
            "in": {"measurements": definition},
        }

        with pytest.raises(ValueError):
            configuration.validate_pipeline(config)

    @pytest.mark.parametrize("name", ["", " "])
    def test_invalid_input_dataset_name(self, name):
        config = {
            "name": "test_pipeline",
            "in": {name: {}},
        }

        with pytest.raises(ValueError):
            configuration.validate_pipeline(config)

    @pytest.mark.parametrize(
        "definition",
        [
            {"sql": "sql/test.sql"},
            {"sql": "sql/test.sql", "result": "measurements_inter"},
            {"sql": "sql/test.sql", "audit": {"enabled": False}},
        ],
    )
    def test_valid_manipulation_definition(self, definition):
        config = {
            "name": "test_pipeline",
            "manipulate": [definition],
        }

        assert configuration.validate_pipeline(config) is None

    @pytest.mark.parametrize(
        "definition",
        [
            {},
            [],
            None,
            {"sql": None},
            {"sql": 123},
            {"sql": ""},
            {"sql": " "},
            {"sql": "/sql/test.sql"},
            {"sql": "../sql/test.sql"},
            {"sql": "s3://bucket/test.sql"},
            {"sql": "sql/test.sql", "result": ""},
            {"sql": "sql/test.sql", "result": None},
            {"sql": "sql/test.sql", "result": 123},
            {"sql": "sql/test.sql", "audit": []},
            {"sql": "sql/test.sql", "audit": {"enabled": "true"}},
            {"sql": "sql/test.sql", "unknown": True},
        ],
    )
    def test_invalid_manipulation_definition(self, definition):
        config = {
            "name": "test_pipeline",
            "manipulate": [definition],
        }

        with pytest.raises(ValueError):
            configuration.validate_pipeline(config)

    @pytest.mark.parametrize(
        "definition",
        [
            {},
            {
                "source": "measurements",
                "type": "table",
                "location": "silver.measurements",
            },
            {
                "source": "measurements",
                "type": "file",
                "location": "silver/measurements",
                "format": "parquet",
                "mode": "overwrite",
            },
            {"partitionBy": "year"},
            {"partitionBy": ["year", "month"]},
            {"partitionBy": []},
            {"options": {"overwriteSchema": False}},
            {"audit": {"enabled": False}},
            {"customSparkParameter": True},
        ],
    )
    def test_valid_output_definition(self, definition):
        config = {
            "name": "test_pipeline",
            "out": {"measurements": definition},
        }

        assert configuration.validate_pipeline(config) is None

    @pytest.mark.parametrize(
        "definition",
        [
            [],
            None,
            {"source": ""},
            {"source": 123},
            {"type": "unknown"},
            {"type": 123},
            {"type": ""},
            {"location": ""},
            {"location": 123},
            {"format": ""},
            {"format": 123},
            {"mode": ""},
            {"mode": 123},
            {"partitionBy": ""},
            {"partitionBy": 123},
            {"partitionBy": ["year", 123]},
            {"partitionBy": ["year", ""]},
            {"partitionBy": None},
            {"options": []},
            {"options": {"overwriteSchema": None}},
            {"audit": []},
            {"audit": {"enabled": "true"}},
        ],
    )
    def test_invalid_output_definition(self, definition):
        config = {
            "name": "test_pipeline",
            "out": {"measurements": definition},
        }

        with pytest.raises(ValueError):
            configuration.validate_pipeline(config)

    @pytest.mark.parametrize("name", ["", " "])
    def test_invalid_output_operation_name(self, name):
        config = {
            "name": "test_pipeline",
            "out": {name: {}},
        }

        with pytest.raises(ValueError):
            configuration.validate_pipeline(config)

    @pytest.mark.parametrize(
        "sections",
        [
            {
                "in": {"measurements": {}},
                "manipulate": [
                    {"sql": "sql/test.sql", "result": "measurements"},
                ],
            },
            {
                "manipulate": [
                    {"sql": "sql/first.sql", "result": "inter"},
                    {"sql": "sql/second.sql", "result": "inter"},
                ],
            },
            {
                "in": {
                    "measurements": {},
                    "Measurements": {},
                },
            },
        ],
    )
    def test_duplicate_dataset_names(self, sections):
        config = {"name": "test_pipeline", **sections}

        with pytest.raises(ValueError, match="Duplicate logical dataset"):
            configuration.validate_pipeline(config)

    def test_distinct_dataset_names(self):
        config = {
            "name": "test_pipeline",
            "in": {"measurements": {}},
            "manipulate": [
                {"sql": "sql/first.sql", "result": "inter"},
                {"sql": "sql/second.sql", "result": "standardized"},
            ],
        }

        assert configuration.validate_pipeline(config) is None

    def test_output_name_can_match_dataset_name(self):
        config = {
            "name": "test_pipeline",
            "in": {"measurements": {}},
            "out": {
                "measurements": {"source": "measurements"},
            },
        }

        assert configuration.validate_pipeline(config) is None

class TestValidateConfiguration:

    @pytest.fixture
    def project(self):
        return {
            "name": "test_project",
            "directories": {
                "environments": "config/environments",
                "pipelines": "config/pipelines",
            },
        }

    @pytest.fixture
    def environment(self):
        return {
            "catalog": "test_catalog",
            "storage_root": "/Volumes/test_catalog",
        }

    def test_read_without_sql_directory(self, project, environment):
        pipeline = {
            "name": "test_pipeline",
            "in": {
                "measurements": {
                    "type": "table",
                    "location": "bronze.measurements",
                },
            },
        }

        assert configuration.validate_configuration(
            project, environment, pipeline
        ) is None

    def test_manipulation_requires_sql_directory(
        self, project, environment
    ):
        pipeline = {
            "name": "test_pipeline",
            "manipulate": [{"sql": "sql/test.sql"}],
        }

        with pytest.raises(ValueError, match="SQL directory is required"):
            configuration.validate_configuration(
                project, environment, pipeline
            )

    def test_manipulation_with_sql_directory(
        self, project, environment
    ):
        project["directories"]["sql"] = "sql"

        pipeline = {
            "name": "test_pipeline",
            "manipulate": [{"sql": "sql/test.sql"}],
        }

        assert configuration.validate_configuration(
            project, environment, pipeline
        ) is None