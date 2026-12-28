########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261217
# Description:         Source provenance unit tests.
#
########################################################################

import hashlib
import json
from datetime import datetime, timezone
from uuid import UUID

import pytest

from data_engineering_core import provenance


@pytest.fixture
def configuration(tmp_path):
    return {
        "environment": {
            "storage_root": str(tmp_path),
            "operations": {
                "provenance": "operations/provenance",
            },
        },
    }


@pytest.fixture
def source_file(tmp_path):
    path = tmp_path / "measurements.csv"

    path.write_bytes(
        b"pigeon_id,weight_g\n1,350\n2,420\n"
    )

    return path


def test_utc_timestamp():
    before = datetime.now(timezone.utc)

    timestamp = datetime.fromisoformat(
        provenance.utc_timestamp()
    )

    after = datetime.now(timezone.utc)

    assert timestamp.utcoffset().total_seconds() == 0
    assert before <= timestamp <= after


def test_default_checksum(source_file):
    assert provenance.checksum(source_file) == {
        "algorithm": "sha256",
        "value": hashlib.sha256(
            source_file.read_bytes()
        ).hexdigest(),
    }


@pytest.mark.parametrize("algorithm", ["sha384", "sha512"])
def test_configurable_checksum(source_file, algorithm):
    assert provenance.checksum(source_file, algorithm) == {
        "algorithm": algorithm,
        "value": hashlib.new(
            algorithm,
            source_file.read_bytes(),
        ).hexdigest(),
    }


def test_large_file_checksum(tmp_path):
    path = tmp_path / "large.bin"
    contents = b"provenance" * 300000

    path.write_bytes(contents)

    assert provenance.checksum(path)["value"] == (
        hashlib.sha256(contents).hexdigest()
    )


def test_empty_file_checksum(tmp_path):
    path = tmp_path / "empty.bin"
    path.touch()

    assert provenance.checksum(path)["value"] == (
        hashlib.sha256(b"").hexdigest()
    )


def test_checksum_changes_with_contents(source_file):
    original = provenance.checksum(source_file)

    source_file.write_bytes(b"changed contents")

    assert provenance.checksum(source_file) != original


def test_missing_checksum_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        provenance.checksum(tmp_path / "missing.csv")


def test_invalid_checksum_algorithm(source_file):
    with pytest.raises(ValueError):
        provenance.checksum(
            source_file,
            "invalid-algorithm",
        )


def test_variable_length_checksum_algorithm(source_file):
    with pytest.raises(ValueError, match="fixed digest length"):
        provenance.checksum(source_file, "shake_128")


def test_complete_record(source_file):
    metadata = {
        "project": "test_project",
        "environment": "dev",
        "pipeline": "source_acquisition",
        "execution_id": "execution-001",
        "correlation_id": "correlation-001",
        "unrelated": "not included",
    }

    result = provenance.create_record(
        source_name="Example publication",
        source_location="https://example.org/publication",
        source_version="First edition",
        original_filename="publication.pdf",
        source_references=["Chapter V", "Page 155"],
        acquisition_timestamp="2026-12-16T12:00:00+00:00",
        acquisition_method="manual_transcription",
        file_path=source_file,
        metadata=metadata,
    )

    assert result["schema_version"] == 1
    assert UUID(result["provenance_id"]).version == 4
    assert result["creation_timestamp"].endswith("+00:00")

    assert result["source"] == {
        "name": "Example publication",
        "location": "https://example.org/publication",
        "version": "First edition",
        "original_filename": "publication.pdf",
        "references": ["Chapter V", "Page 155"],
    }

    assert result["acquisition"] == {
        "timestamp": "2026-12-16T12:00:00+00:00",
        "method": "manual_transcription",
    }

    assert result["file"] == {
        "location": str(source_file),
        "checksum": provenance.checksum(source_file),
    }

    assert result["execution"] == {
        "project": "test_project",
        "environment": "dev",
        "pipeline": "source_acquisition",
        "batch_id": None,
        "correlation_id": "correlation-001",
        "execution_id": "execution-001",
        "operation_id": None,
    }

    assert "timestamp" not in result


def test_unknown_provenance_attributes():
    result = provenance.create_record(
        source_name="Historical source",
    )

    assert result["source"] == {
        "name": "Historical source",
        "location": None,
        "version": None,
        "original_filename": None,
        "references": None,
    }

    assert result["acquisition"] == {
        "timestamp": None,
        "method": None,
    }

    assert result["file"] == {
        "location": None,
        "checksum": None,
    }

    assert all(
        value is None
        for value in result["execution"].values()
    )


def test_unique_provenance_identifiers():
    first = provenance.create_record(source_name="Source")
    second = provenance.create_record(source_name="Source")

    assert first["provenance_id"] != second["provenance_id"]


@pytest.mark.parametrize(
    "timestamp",
    [
        "2026-12-16T07:00:00-05:00",
        "2026-12-16T12:00:00Z",
        datetime(2026, 12, 16, 12, tzinfo=timezone.utc),
    ],
)
def test_acquisition_timestamp_normalization(timestamp):
    result = provenance.create_record(
        source_name="Source",
        acquisition_timestamp=timestamp,
    )

    assert result["acquisition"]["timestamp"] == (
        "2026-12-16T12:00:00+00:00"
    )


@pytest.mark.parametrize(
    "timestamp",
    [
        "2026-12-16T12:00:00",
        datetime(2026, 12, 16, 12),
    ],
)
def test_acquisition_timestamp_requires_timezone(timestamp):
    with pytest.raises(ValueError, match="timezone"):
        provenance.create_record(
            source_name="Source",
            acquisition_timestamp=timestamp,
        )


def test_invalid_acquisition_timestamp():
    with pytest.raises(ValueError):
        provenance.create_record(
            source_name="Source",
            acquisition_timestamp="invalid-timestamp",
        )


@pytest.mark.parametrize(
    "method",
    ["download", "manual_transcription"],
)
def test_acquisition_method(method):
    result = provenance.create_record(
        source_name="Source",
        acquisition_method=method,
    )

    assert result["acquisition"]["method"] == method


@pytest.mark.parametrize("name", ["", "   ", None, 123])
def test_invalid_source_name(name):
    with pytest.raises(ValueError, match="Source name"):
        provenance.create_record(source_name=name)


@pytest.mark.parametrize(
    "parameters",
    [
        {"source_location": ""},
        {"source_version": ""},
        {"original_filename": ""},
        {"acquisition_method": ""},
        {"source_references": "Chapter V"},
        {"source_references": [""]},
        {"source_references": [123]},
    ],
)
def test_invalid_source_attributes(parameters):
    with pytest.raises(ValueError):
        provenance.create_record(
            source_name="Source",
            **parameters,
        )


def test_references_are_independent():
    references = ["Chapter V"]

    result = provenance.create_record(
        source_name="Source",
        source_references=references,
    )

    references.append("Chapter VI")

    assert result["source"]["references"] == ["Chapter V"]


def test_independent_recording(source_file):
    result = provenance.record(
        source_name="Independent source",
        file_path=source_file,
    )

    assert result["file"]["checksum"] == (
        provenance.checksum(source_file)
    )

    assert result["execution"]["execution_id"] is None


def test_partial_execution_association():
    result = provenance.record(
        source_name="Source",
        metadata={
            "project": "test_project",
            "environment": "dev",
        },
    )

    assert result["execution"]["project"] == "test_project"
    assert result["execution"]["environment"] == "dev"
    assert result["execution"]["execution_id"] is None


def test_provenance_path(configuration, tmp_path):
    result = provenance.create_record(
        source_name="Source",
        acquisition_timestamp="2020-01-01T00:00:00+00:00",
    )

    result["creation_timestamp"] = (
        "2026-12-17T12:00:00+00:00"
    )

    expected = (
        tmp_path
        / "operations"
        / "provenance"
        / "20261217"
        / f'{result["provenance_id"]}.json'
    )

    assert provenance.provenance_path(
        configuration,
        result,
    ) == expected


def test_persistent_record(configuration, source_file):
    result = provenance.record(
        configuration,
        persistent=True,
        source_name="Source",
        file_path=source_file,
        acquisition_method="download",
    )

    path = provenance.provenance_path(
        configuration,
        result,
    )

    assert path.is_file()

    assert json.loads(
        path.read_text(encoding="utf-8")
    ) == result


def test_nonpersistent_record(configuration):
    result = provenance.record(
        configuration,
        persistent=False,
        source_name="Source",
    )

    assert not provenance.provenance_path(
        configuration,
        result,
    ).exists()


def test_persistence_requires_configuration():
    with pytest.raises(ValueError, match="Configuration"):
        provenance.record(
            persistent=True,
            source_name="Source",
        )


def test_persistence_does_not_overwrite(configuration):
    result = provenance.create_record(
        source_name="Original source",
    )

    path = provenance.persist(configuration, result)
    original = path.read_bytes()

    result["source"]["name"] = "Changed source"

    with pytest.raises(FileExistsError):
        provenance.persist(configuration, result)

    assert path.read_bytes() == original


def test_persistence_failure_propagates(
    configuration,
    monkeypatch,
):
    error = OSError("Provenance persistence failed")

    def failing_persist(*args, **kwargs):
        raise error

    monkeypatch.setattr(
        provenance,
        "persist",
        failing_persist,
    )

    with pytest.raises(OSError) as caught:
        provenance.record(
            configuration,
            persistent=True,
            source_name="Source",
        )

    assert caught.value is error
