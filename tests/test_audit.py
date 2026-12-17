########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261217
# Description:         Operational audit unit tests.
#
########################################################################

import json
from decimal import Decimal
from uuid import UUID

import pytest

from data_engineering_core import audit


@pytest.mark.parametrize(
    "name",
    [
        *sorted(audit.RESERVED_METRICS),
        "RECORD_COUNT",
        "Committed_Record_Count",
        "destination_weight_sum",
        "DESTINATION_WEIGHT_SUM",
    ],
)
def test_reserved_metric_names(name):
    with pytest.raises(ValueError, match="Reserved audit metric"):
        audit.expressions({
            "metrics": {
                name: "COUNT(*)",
            },
        })


def test_duplicate_metric_names():
    with pytest.raises(ValueError, match="Duplicate audit metric"):
        audit.expressions({
            "metrics": {
                "weight_sum": "SUM(weight_g)",
                "WEIGHT_SUM": "SUM(weight_g)",
            },
        })


def test_default_metric():
    assert audit.expressions({}) == {
        "record_count": "COUNT(*)",
    }


def test_configured_metrics():
    assert audit.expressions({
        "metrics": {
            "weight_sum": "SUM(weight_g)",
        },
    }) == {
        "record_count": "COUNT(*)",
        "weight_sum": "SUM(weight_g)",
    }


@pytest.mark.parametrize(
    ("value", "available", "expected_value", "status"),
    [
        (0, True, 0, "available"),
        (None, True, None, "available"),
        (None, False, None, "unavailable"),
    ],
)
def test_metric_availability(
    value,
    available,
    expected_value,
    status,
):
    assert audit.metric(
        value,
        "aggregation",
        available=available,
    ) == {
        "value": expected_value,
        "method": "aggregation",
        "status": status,
    }


def test_record_schema():
    metadata = {
        "project": "test",
        "pipeline": "measurements",
        "environment": "dev",
        "execution_id": "execution-001",
        "correlation_id": "correlation-001",
        "unrelated": "not included",
    }

    record = audit.create_record(
        metadata,
        "write",
        "measurements",
        "/test/measurements",
        {
            "record_count": audit.metric(5, "observation"),
        },
        write_id="write-001",
    )

    assert record["schema_version"] == 1
    assert UUID(record["audit_id"]).version == 4
    assert record["timestamp"].endswith("+00:00")

    assert record["execution"] == {
        key: value
        for key, value in metadata.items()
        if key != "unrelated"
    }

    assert record["operation"] == "write"
    assert record["dataset"] == "measurements"
    assert record["location"] == "/test/measurements"
    assert record["write_id"] == "write-001"
    assert record["metrics"]["record_count"]["value"] == 5


def test_persistence(tmp_path):
    configuration = {
        "environment": {
            "storage_root": str(tmp_path),
            "operations": {
                "audits": "operations/audits",
            },
        },
    }

    record = audit.create_record(
        {"execution_id": "execution-001"},
        "read",
        "measurements",
        "/test/measurements",
        {
            "record_count": audit.metric(5, "aggregation"),
            "weight_sum": audit.metric(
                Decimal("1880.123456789"),
                "aggregation",
            ),
        },
    )

    path = audit.persist(configuration, record)

    assert path == audit.audit_path(configuration, record)

    persisted = json.loads(path.read_text(encoding="utf-8"))

    assert persisted["audit_id"] == record["audit_id"]
    assert persisted["metrics"]["record_count"]["value"] == 5

    assert persisted["metrics"]["weight_sum"]["value"] == (
        "1880.123456789"
    )

    original = path.read_bytes()

    with pytest.raises(FileExistsError):
        audit.persist(configuration, record)

    assert path.read_bytes() == original
