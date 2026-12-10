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

class TestMerge:

    @pytest.mark.parametrize(
        "base, override, expected",
        [
            ({"a": 1}, {}, {"a": 1}),
            ({}, {"a": 1}, {"a": 1}),
            ({"a": "csv"}, {"a": "json"}, {"a": "json"}),
            ({"a": 1}, {"a": 2}, {"a": 2}),
            ({"a": True}, {"a": False}, {"a": False}),
            ({"a": 10}, {"a": 0}, {"a": 0}),
            ({"a": [1, 2]}, {"a": [3]}, {"a": [3]}),
            ({"a": [1, 2]}, {"a": []}, {"a": []}),
            ({"a": {"b": 1}}, {"a": {}}, {"a": {"b": 1}}),
            (
                {"options": {"header": True, "delimiter": "|"}},
                {"options": {"header": False}},
                {"options": {"header": False, "delimiter": "|"}},
            ),
            (
                {"a": {"b": {"c": 1, "d": 2}}},
                {"a": {"b": {"c": 3}}},
                {"a": {"b": {"c": 3, "d": 2}}},
            ),
        ],
    )
    def test_merge(self, base, override, expected):
        assert configuration._merge(base, override) == expected

    @pytest.mark.parametrize(
        "base, override",
        [
            ({"a": None}, {}),
            ({}, {"a": None}),
            ({}, {"a": {"b": None}}),
            ({}, {"a": [None]}),
        ],
    )
    def test_reject_null(self, base, override):
        with pytest.raises(ValueError, match="must not be null"):
            configuration._merge(base, override)

    def test_merge_does_not_modify_originals(self):
        base = {"options": {"header": True}}
        override = {"partitionBy": ["year"]}

        result = configuration._merge(base, override)

        result["options"]["header"] = False
        result["partitionBy"].append("month")

        assert base == {"options": {"header": True}}
        assert override == {"partitionBy": ["year"]}

class TestResolveFormatDefaults:

    @pytest.fixture
    def defaults(self):
        return {
            "options": {
                "encoding": "UTF-8",
                "delimiter": "|",
            },
            "formats": {
                "csv": {
                    "options": {
                        "delimiter": ",",
                        "header": True,
                    },
                },
            },
        }

    def test_matching_format(self, defaults):
        assert configuration._resolve_format_defaults(
            defaults, "csv"
        ) == {
            "options": {
                "encoding": "UTF-8",
                "delimiter": ",",
                "header": True,
            },
        }

    @pytest.mark.parametrize("data_format", [None, "json"])
    def test_no_matching_format(self, defaults, data_format):
        assert configuration._resolve_format_defaults(
            defaults, data_format
        ) == {
            "options": {
                "encoding": "UTF-8",
                "delimiter": "|",
            },
        }

    def test_empty_defaults(self):
        assert configuration._resolve_format_defaults(
            {}, "csv"
        ) == {}

class TestResolveFormat:

    @pytest.mark.parametrize(
        "settings, expected",
        [
            ([], None),
            ([{}, {}], None),
            ([{"format": "csv"}, {}], "csv"),
            ([{}, {"format": "json"}], "json"),
            (
                [{"format": "csv"}, {"format": "parquet"}],
                "parquet",
            ),
            (
                [{"format": "csv"}, {"format": "json"}, {}],
                "json",
            ),
            (
                [{"formats": {"csv": {"options": {}}}}],
                None,
            ),
        ],
    )
    def test_resolve_format(self, settings, expected):
        assert configuration._resolve_format(
            *settings
        ) == expected

class TestResolveOperationDefaults:

    def test_scope_precedence(self):
        project = {
            "defaults": {
                "read": {
                    "options": {"encoding": "UTF-8"},
                    "formats": {
                        "csv": {"options": {"delimiter": "|"}},
                    },
                },
            },
        }

        environment = {
            "defaults": {
                "read": {
                    "options": {"delimiter": ","},
                },
            },
        }

        pipeline = {
            "defaults": {
                "read": {
                    "formats": {
                        "csv": {"options": {"header": True}},
                    },
                },
            },
        }

        assert configuration._resolve_operation_defaults(
            "read", "csv", project, environment, pipeline
        ) == {
            "options": {
                "encoding": "UTF-8",
                "delimiter": ",",
                "header": True,
            },
        }

    def test_core_write_defaults(self):
        assert configuration._resolve_operation_defaults(
            "write", None, configuration._CORE_DEFAULTS
        ) == {"mode": "overwrite"}

    def test_core_read_defaults(self):
        assert configuration._resolve_operation_defaults(
            "read", None, configuration._CORE_DEFAULTS
        ) == {}

    def test_operation_isolation(self):
        config = {
            "defaults": {
                "read": {"format": "csv"},
                "write": {"mode": "append"},
            },
        }

        assert configuration._resolve_operation_defaults(
            "write", None, config
        ) == {"mode": "append"}

    def test_missing_defaults(self):
        assert configuration._resolve_operation_defaults(
            "read", "csv", {}, {}, {}
        ) == {}

class TestResolveOperation:

    def test_explicit_override(self):
        project = {
            "defaults": {
                "read": {
                    "format": "csv",
                    "options": {
                        "header": False,
                        "encoding": "UTF-8",
                    },
                },
            },
        }

        definition = {
            "type": "file",
            "location": "bronze/measurements.csv",
            "options": {"header": True},
        }

        assert configuration._resolve_operation(
            "read", definition, project
        ) == {
            "type": "file",
            "location": "bronze/measurements.csv",
            "format": "csv",
            "options": {
                "header": True,
                "encoding": "UTF-8",
            },
        }

    def test_explicit_format_selects_defaults(self):
        project = {
            "defaults": {
                "read": {
                    "format": "csv",
                    "formats": {
                        "csv": {"options": {"header": True}},
                        "json": {"options": {"multiLine": True}},
                    },
                },
            },
        }

        assert configuration._resolve_operation(
            "read", {"format": "json"}, project
        ) == {
            "format": "json",
            "options": {"multiLine": True},
        }

    def test_explicit_write_mode(self):
        assert configuration._resolve_operation(
            "write",
            {"mode": "append"},
            configuration._CORE_DEFAULTS,
        ) == {"mode": "append"}

    def test_inherited_location(self):
        environment = {
            "defaults": {
                "read": {
                    "type": "table",
                    "location": "bronze.measurements",
                },
            },
        }

        assert configuration._resolve_operation(
            "read", {}, environment
        ) == {
            "type": "table",
            "location": "bronze.measurements",
        }

    def test_no_configured_defaults(self):
        definition = {"type": "table"}

        assert configuration._resolve_operation(
            "read", definition
        ) == definition

class TestManagedTableDefaults:

    def test_managed_table_defaults_to_delta(self):
        assert configuration._resolve_operation(
            "write",
            {"type": "table"},
            configuration._CORE_DEFAULTS,
        ) == {
            "type": "table",
            "format": "delta",
            "mode": "overwrite",
        }

    def test_file_does_not_default_to_delta(self):
        assert configuration._resolve_operation(
            "write",
            {"type": "file"},
            configuration._CORE_DEFAULTS,
        ) == {
            "type": "file",
            "mode": "overwrite",
        }

    def test_explicit_format_is_preserved(self):
        result = configuration._resolve_operation(
            "write",
            {"type": "table", "format": "parquet"},
            configuration._CORE_DEFAULTS,
        )

        assert result["format"] == "parquet"

    def test_delta_specific_defaults(self):
        project = {
            "defaults": {
                "write": {
                    "formats": {
                        "delta": {
                            "options": {"mergeSchema": False},
                        },
                    },
                },
            },
        }

        result = configuration._resolve_operation(
            "write",
            {"type": "table"},
            configuration._CORE_DEFAULTS,
            project,
        )

        assert result["format"] == "delta"
        assert result["options"] == {"mergeSchema": False}

    def test_conflicting_format(self):
        project = {
            "defaults": {
                "read": {
                    "format": "csv",
                    "formats": {
                        "csv": {"format": "json"},
                    },
                },
            },
        }

        with pytest.raises(
            ValueError, match="Conflicting operation format"
        ):
            configuration._resolve_operation(
                "read", {}, project
            )


class TestResolveLogging:

    def test_core_logging_defaults(self):
        assert configuration._resolve_logging(
            configuration._CORE_DEFAULTS
        ) == {
            "level": "INFO",
            "console": True,
            "persistent": False,
        }

    def test_logging_precedence(self):
        project = {
            "logging": {
                "level": "DEBUG",
                "persistent": True,
                "levels": {"silver": "DEBUG"},
            },
        }

        environment = {
            "logging": {"level": "WARNING"},
        }

        pipeline = {
            "logging": {
                "console": False,
                "levels": {"gold": "ERROR"},
            },
        }

        assert configuration._resolve_logging(
            configuration._CORE_DEFAULTS,
            project,
            environment,
            pipeline,
        ) == {
            "level": "WARNING",
            "console": False,
            "persistent": True,
            "levels": {
                "silver": "DEBUG",
                "gold": "ERROR",
            },
        }


class TestResolveAudit:

    def test_core_audit_defaults(self):
        assert configuration._resolve_audit(
            configuration._CORE_DEFAULTS
        ) == {
            "enabled": True,
            "persistent": False,
            "verify_destination": False,
        }

    def test_audit_precedence(self):
        project = {
            "audit": {
                "persistent": True,
                "metrics": {"total": "SUM(amount)"},
            },
        }

        pipeline = {
            "audit": {
                "verify_destination": True,
            },
        }

        operation = {
            "audit": {
                "metrics": {"maximum": "MAX(amount)"},
            },
        }

        assert configuration._resolve_audit(
            configuration._CORE_DEFAULTS,
            project,
            pipeline,
            operation,
            execution_override={"enabled": False},
        ) == {
            "enabled": False,
            "persistent": True,
            "verify_destination": True,
            "metrics": {
                "total": "SUM(amount)",
                "maximum": "MAX(amount)",
            },
        }

    def test_invalid_execution_override(self):
        with pytest.raises(ValueError):
            configuration._resolve_audit(
                configuration._CORE_DEFAULTS,
                execution_override={"enabled": "false"},
            )


class TestResolveConfiguration:

    @pytest.fixture
    def project(self):
        return {
            "name": "test_project",
            "directories": {
                "environments": "config/environments",
                "pipelines": "config/pipelines",
                "sql": "sql",
            },
            "defaults": {
                "read": {
                    "format": "csv",
                    "options": {"header": False},
                },
            },
        }

    @pytest.fixture
    def environment(self):
        return {
            "catalog": "test_catalog",
            "storage_root": "/Volumes/test_catalog",
        }

    @pytest.fixture
    def pipeline(self):
        return {
            "name": "test_pipeline",
            "in": {
                "measurements": {
                    "type": "file",
                    "location": "bronze/measurements.csv",
                    "options": {"header": True},
                },
            },
            "manipulate": [
                {
                    "sql": "sql/standardize.sql",
                    "result": "standardized",
                },
            ],
            "out": {
                "standardized": {
                    "source": "standardized",
                    "type": "table",
                    "location": "silver.standardized",
                },
            },
        }

    def test_complete_resolution(
        self, project, environment, pipeline
    ):
        result = configuration.resolve_configuration(
            project, environment, pipeline
        )

        assert result["project"]["name"] == "test_project"
        assert result["environment"] == environment

        reader = result["pipeline"]["in"]["measurements"]

        assert reader["format"] == "csv"
        assert reader["options"]["header"] is True
        assert reader["audit"]["enabled"] is True

        manipulation = result["pipeline"]["manipulate"][0]

        assert manipulation["result"] == "standardized"
        assert manipulation["audit"]["enabled"] is True

        writer = result["pipeline"]["out"]["standardized"]

        assert writer["format"] == "delta"
        assert writer["mode"] == "overwrite"
        assert writer["audit"]["enabled"] is True

        assert result["logging"]["level"] == "INFO"
        assert result["audit"]["enabled"] is True

    def test_execution_audit_override(
        self, project, environment, pipeline
    ):
        result = configuration.resolve_configuration(
            project,
            environment,
            pipeline,
            audit_override={"enabled": False},
        )

        assert result["audit"]["enabled"] is False

        assert result["pipeline"]["in"][
            "measurements"
        ]["audit"]["enabled"] is False

        assert result["pipeline"]["manipulate"][
            0
        ]["audit"]["enabled"] is False

        assert result["pipeline"]["out"][
            "standardized"
        ]["audit"]["enabled"] is False

    def test_configuration_is_not_modified(
        self, project, environment, pipeline
    ):
        from copy import deepcopy

        originals = deepcopy(
            (project, environment, pipeline)
        )

        result = configuration.resolve_configuration(
            project, environment, pipeline
        )

        result["project"]["directories"]["sql"] = "changed"
        result["environment"]["catalog"] = "changed"
        result["pipeline"]["in"]["measurements"][
            "options"
        ]["header"] = False

        assert (project, environment, pipeline) == originals

    def test_configuration_boundaries(
        self, project, environment, pipeline
    ):
        result = configuration.resolve_configuration(
            project, environment, pipeline
        )

        assert "defaults" not in result["project"]
        assert "defaults" not in result["pipeline"]
        assert "catalog" not in result["pipeline"]
        assert "directories" not in result["environment"]

    def test_invalid_configuration(
        self, project, environment, pipeline
    ):
        del environment["catalog"]

        with pytest.raises(ValueError):
            configuration.resolve_configuration(
                project, environment, pipeline
            )

class TestEffectiveInput:

    @pytest.mark.parametrize(
        "definition",
        [
            {},
            {"type": "file"},
            {"type": "table"},
            {
                "type": "file",
                "location": "bronze/file.csv",
            },
        ],
    )
    def test_missing_attributes(self, definition):
        with pytest.raises(
            ValueError, match="Missing required property"
        ):
            configuration._validate_effective_input(
                definition
            )

    @pytest.mark.parametrize(
        "definition",
        [
            {
                "type": "file",
                "location": "bronze/file.csv",
                "format": "csv",
            },
            {
                "type": "table",
                "location": "bronze.measurements",
            },
        ],
    )
    def test_valid_input(self, definition):
        assert configuration._validate_effective_input(
            definition
        ) is None

    @pytest.mark.parametrize(
        "location",
        [
            "/Volumes/production/file.csv",
            "../file.csv",
            "s3://production/file.csv",
            "dbfs:/production/file.csv",
            "file:/etc/file.csv",
            "C:\\production\\file.csv",
        ],
    )
    def test_invalid_file_location(self, location):
        definition = {
            "type": "file",
            "location": location,
            "format": "csv",
        }

        with pytest.raises(
            ValueError, match="must be a relative path"
        ):
            configuration._validate_effective_input(
                definition
            )

    @pytest.mark.parametrize(
        "location",
        [
            "production.bronze.measurements",
            "measurements",
            ".measurements",
            "bronze.",
            "bronze..measurements",
            "bronze/measurements",
        ],
    )
    def test_invalid_table_location(self, location):
        definition = {
            "type": "table",
            "location": location,
        }

        with pytest.raises(
            ValueError, match="schema.table"
        ):
            configuration._validate_effective_input(
                definition
            )


class TestEffectiveOutput:

    @pytest.fixture
    def definition(self):
        return {
            "source": "measurements",
            "type": "table",
            "location": "silver.measurements",
            "format": "delta",
            "mode": "overwrite",
        }

    @pytest.mark.parametrize(
        "attribute",
        ["source", "type", "location", "format", "mode"],
    )
    def test_missing_attributes(
        self, definition, attribute
    ):
        del definition[attribute]

        with pytest.raises(
            ValueError, match="Missing required property"
        ):
            configuration._validate_effective_output(
                definition
            )

    def test_valid_output(self, definition):
        assert configuration._validate_effective_output(
            definition
        ) is None

    def test_invalid_table_format(self, definition):
        definition["format"] = "parquet"

        with pytest.raises(
            ValueError, match="must be delta"
        ):
            configuration._validate_effective_output(
                definition
            )

    def test_valid_file_output(self, definition):
        definition.update({
            "type": "file",
            "location": "silver/measurements.parquet",
            "format": "parquet",
        })

        assert configuration._validate_effective_output(
            definition
        ) is None

    def test_invalid_inherited_mode(self, definition):
        definition["mode"] = 123

        with pytest.raises(ValueError, match="must be str"):
            configuration._validate_effective_output(
                definition
            )


class TestDatasetReferences:

    def test_input_reference(self):
        pipeline = {
            "in": {"measurements": {}},
            "out": {
                "output": {"source": "measurements"},
            },
        }

        configuration._validate_dataset_references(
            pipeline, ()
        )

    def test_manipulation_reference(self):
        pipeline = {
            "manipulate": [
                {"result": "standardized"},
            ],
            "out": {
                "output": {"source": "standardized"},
            },
        }

        configuration._validate_dataset_references(
            pipeline, ()
        )

    def test_caller_provided_reference(self):
        pipeline = {
            "out": {
                "output": {"source": "measurements"},
            },
        }

        configuration._validate_dataset_references(
            pipeline, ("measurements",)
        )

    def test_unknown_reference(self):
        pipeline = {
            "out": {
                "output": {"source": "unknown"},
            },
        }

        with pytest.raises(
            ValueError, match="Unknown output source"
        ):
            configuration._validate_dataset_references(
                pipeline, ()
            )

    def test_duplicate_caller_dataset(self):
        pipeline = {
            "in": {"measurements": {}},
        }

        with pytest.raises(
            ValueError, match="Duplicate logical dataset"
        ):
            configuration._validate_dataset_references(
                pipeline, ("Measurements",)
            )


class TestOperationalStorage:

    @pytest.fixture
    def config(self):
        return {
            "environment": {},
            "pipeline": {},
            "logging": {"persistent": False},
            "audit": {
                "enabled": True,
                "persistent": False,
            },
        }

    def test_nonpersistent_operations(self, config):
        configuration._validate_operational_storage(config)

    def test_persistent_logging_requires_location(self, config):
        config["logging"]["persistent"] = True

        with pytest.raises(
            ValueError, match="operations.logs"
        ):
            configuration._validate_operational_storage(
                config
            )

    def test_persistent_logging_with_location(self, config):
        config["logging"]["persistent"] = True

        config["environment"]["operations"] = {
            "logs": "operations/logs",
        }

        configuration._validate_operational_storage(config)

    def test_persistent_audit_requires_location(self, config):
        config["audit"]["persistent"] = True

        with pytest.raises(
            ValueError, match="operations.audits"
        ):
            configuration._validate_operational_storage(
                config
            )

    def test_persistent_audit_with_location(self, config):
        config["audit"]["persistent"] = True

        config["environment"]["operations"] = {
            "audits": "operations/audits",
        }

        configuration._validate_operational_storage(config)

    def test_disabled_audit(self, config):
        config["audit"].update({
            "enabled": False,
            "persistent": True,
        })

        configuration._validate_operational_storage(config)

    @pytest.mark.parametrize(
        "pipeline",
        [
            {
                "in": {
                    "input": {
                        "audit": {
                            "enabled": True,
                            "persistent": True,
                        },
                    },
                },
            },
            {
                "manipulate": [
                    {
                        "audit": {
                            "enabled": True,
                            "persistent": True,
                        },
                    },
                ],
            },
            {
                "out": {
                    "output": {
                        "audit": {
                            "enabled": True,
                            "persistent": True,
                        },
                    },
                },
            },
        ],
    )
    def test_operation_audit_requires_location(
        self, config, pipeline
    ):
        config["pipeline"] = pipeline

        with pytest.raises(
            ValueError, match="operations.audits"
        ):
            configuration._validate_operational_storage(
                config
            )


class TestEffectiveConfigurationIntegration:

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

    def test_inherited_required_attributes(
        self, project, environment
    ):
        project["defaults"] = {
            "read": {
                "type": "file",
                "format": "csv",
                "location": "bronze/measurements.csv",
            },
        }

        pipeline = {
            "name": "test_pipeline",
            "in": {"measurements": {}},
        }

        result = configuration.resolve_configuration(
            project, environment, pipeline
        )

        assert result["pipeline"]["in"][
            "measurements"
        ]["format"] == "csv"

    def test_missing_effective_attributes(
        self, project, environment
    ):
        pipeline = {
            "name": "test_pipeline",
            "in": {"measurements": {}},
        }

        with pytest.raises(
            ValueError, match="Missing required property"
        ):
            configuration.resolve_configuration(
                project, environment, pipeline
            )

    def test_inherited_environment_violation(
        self, project, environment
    ):
        project["defaults"] = {
            "read": {
                "type": "table",
                "location": "production.bronze.measurements",
            },
        }

        pipeline = {
            "name": "test_pipeline",
            "in": {"measurements": {}},
        }

        with pytest.raises(
            ValueError, match="schema.table"
        ):
            configuration.resolve_configuration(
                project, environment, pipeline
            )

    def test_independent_write(
        self, project, environment
    ):
        pipeline = {
            "name": "test_pipeline",
            "out": {
                "measurements": {
                    "source": "measurements",
                    "type": "table",
                    "location": "silver.measurements",
                },
            },
        }

        result = configuration.resolve_configuration(
            project,
            environment,
            pipeline,
            available_datasets=("measurements",),
        )

        assert result["pipeline"]["out"][
            "measurements"
        ]["format"] == "delta"

    def test_persistent_logging_validation(
        self, project, environment
    ):
        project["logging"] = {"persistent": True}

        pipeline = {
            "name": "test_pipeline",
            "in": {
                "measurements": {
                    "type": "table",
                    "location": "bronze.measurements",
                },
            },
        }

        with pytest.raises(
            ValueError, match="operations.logs"
        ):
            configuration.resolve_configuration(
                project, environment, pipeline
            )

    def test_execution_override_disables_persistent_audit(
        self, project, environment
    ):
        project["audit"] = {"persistent": True}

        pipeline = {
            "name": "test_pipeline",
            "in": {
                "measurements": {
                    "type": "table",
                    "location": "bronze.measurements",
                },
            },
        }

        result = configuration.resolve_configuration(
            project,
            environment,
            pipeline,
            audit_override={"enabled": False},
        )

        assert result["audit"]["enabled"] is False

class TestConfigurationRegression:

    @pytest.mark.parametrize(
        "data_format",
        [[], {}, 123, True, "", " "],
    )
    def test_invalid_inherited_format(self, data_format):
        project = {
            "defaults": {
                "read": {"format": data_format},
            },
        }

        with pytest.raises(ValueError, match="format"):
            configuration._resolve_operation(
                "read", {}, project
            )

    def test_pipeline_audit_overrides_project_read_default(self):
        project = {
            "defaults": {
                "read": {
                    "audit": {"enabled": True},
                },
            },
        }

        pipeline = {
            "audit": {"enabled": False},
        }

        result = configuration._resolve_operation_audit(
            "read",
            {},
            "csv",
            configuration._CORE_DEFAULTS,
            project,
            pipeline,
        )

        assert result["enabled"] is False

    def test_operation_audit_overrides_scope(self):
        pipeline = {
            "audit": {"enabled": False},
        }

        result = configuration._resolve_operation_audit(
            "read",
            {"audit": {"enabled": True}},
            "csv",
            configuration._CORE_DEFAULTS,
            pipeline,
        )

        assert result["enabled"] is True

    def test_execution_audit_overrides_operation(self):
        result = configuration._resolve_operation_audit(
            "write",
            {"audit": {"enabled": True}},
            "delta",
            configuration._CORE_DEFAULTS,
            execution_override={"enabled": False},
        )

        assert result["enabled"] is False

    def test_format_specific_audit(self):
        project = {
            "defaults": {
                "read": {
                    "formats": {
                        "csv": {
                            "audit": {"persistent": True},
                        },
                    },
                },
            },
        }

        result = configuration._resolve_operation_audit(
            "read",
            {},
            "csv",
            configuration._CORE_DEFAULTS,
            project,
        )

        assert result["persistent"] is True

    def test_all_operations_disable_audit(self):
        config = {
            "environment": {},
            "logging": {"persistent": False},
            "audit": {
                "enabled": True,
                "persistent": True,
            },
            "pipeline": {
                "in": {
                    "measurements": {
                        "audit": {"enabled": False},
                    },
                },
            },
        }

        configuration._validate_operational_storage(config)

    def test_missing_effective_operation_audit(self):
        config = {
            "project": {
                "name": "test_project",
                "directories": {
                    "environments": "config/environments",
                    "pipelines": "config/pipelines",
                },
            },
            "environment": {
                "catalog": "sandbox",
                "storage_root": "/Volumes/sandbox",
            },
            "pipeline": {
                "name": "test_pipeline",
                "in": {
                    "measurements": {
                        "type": "table",
                        "location": "bronze.measurements",
                    },
                },
            },
            "logging": {},
            "audit": {},
        }

        with pytest.raises(
            ValueError, match="input.audit"
        ):
            configuration.validate_effective_configuration(
                config
            )
