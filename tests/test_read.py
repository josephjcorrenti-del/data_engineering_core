########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261208
# Description:         Tests for reusable data reading functionality.
#
########################################################################

"""Tests for reusable read operations."""

import json

import pytest

from data_engineering_core import read


class TestJsonAsDict:

    def test_read_json_object(self, tmp_path):
        path = tmp_path / "data.json"
        path.write_text('{"name": "pigeon"}', encoding="utf-8")

        assert read.json_as_dict(path) == {"name": "pigeon"}

    def test_accept_string_path(self, tmp_path):
        path = tmp_path / "data.json"
        path.write_text('{}', encoding="utf-8")

        assert read.json_as_dict(str(path)) == {}

    def test_read_utf8_by_default(self, tmp_path):
        path = tmp_path / "data.json"
        path.write_text('{"name": "café"}', encoding="utf-8")

        assert read.json_as_dict(path) == {"name": "café"}

    def test_read_alternative_encoding(self, tmp_path):
        path = tmp_path / "data.json"
        path.write_text('{"name": "café"}', encoding="latin-1")

        assert read.json_as_dict(
            path, encoding="latin-1"
        ) == {"name": "café"}

    def test_missing_file(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            read.json_as_dict(tmp_path / "missing.json")

    def test_malformed_json(self, tmp_path):
        path = tmp_path / "data.json"
        path.write_text('{"name":', encoding="utf-8")

        with pytest.raises(json.JSONDecodeError):
            read.json_as_dict(path)

    @pytest.mark.parametrize(
        "content",
        ["[]", '"pigeon"', "123", "true", "null"],
    )
    def test_reject_non_object_json(self, tmp_path, content):
        path = tmp_path / "data.json"
        path.write_text(content, encoding="utf-8")

        with pytest.raises(ValueError, match="Expected a JSON object"):
            read.json_as_dict(path)
