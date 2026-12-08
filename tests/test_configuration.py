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
