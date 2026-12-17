"""Verify operational audit metrics using local Spark."""

import pytest

from data_engineering_core import audit


@pytest.fixture
def measurements(spark):
    return spark.sql("""
        SELECT *
        FROM VALUES
            (1, 'Fantail', 350),
            (2, 'Carrier', 420),
            (3, 'Tumbler', 310),
            (4, 'Fantail', 365),
            (5, 'Carrier', 435)
        AS measurements(pigeon_id, breed, weight_g)
    """)


SETTINGS = {
    "metrics": {
        "weight_sum": "SUM(weight_g)",
        "weight_min": "MIN(weight_g)",
        "weight_max": "MAX(weight_g)",
        "weight_avg": "AVG(weight_g)",
    }
}

EXPECTED = {
    "record_count": 5,
    "weight_sum": 1880,
    "weight_min": 310,
    "weight_max": 435,
    "weight_avg": 376.0,
}


def test_aggregate(measurements):
    result = audit.aggregate(measurements, SETTINGS)

    assert result == {
        name: audit.metric(value, "aggregation")
        for name, value in EXPECTED.items()
    }


def test_observation_during_write(measurements, tmp_path):
    observed, observation = audit.observe(
        measurements,
        SETTINGS,
    )

    observed.write.parquet(str(tmp_path / "measurements"))

    result = audit.observed_metrics(
        observation,
        measurements,
        SETTINGS,
    )

    assert result == {
        name: audit.metric(value, "observation")
        for name, value in EXPECTED.items()
    }


def test_empty_dataset(measurements):
    result = audit.aggregate(
        measurements.limit(0),
        SETTINGS,
    )

    assert result["record_count"] == audit.metric(
        0, "aggregation"
    )

    for name in SETTINGS["metrics"]:
        assert result[name] == audit.metric(
            None, "aggregation"
        )


def test_filtered_dataset(measurements):
    result = audit.aggregate(
        measurements.where("weight_g >= 400"),
        SETTINGS,
    )

    assert result["record_count"]["value"] == 2
    assert result["weight_sum"]["value"] == 855


def test_destination_verification(
    spark,
    measurements,
    tmp_path,
):
    destination = str(tmp_path / "measurements")

    measurements.write.parquet(destination)

    result = audit.destination_metrics(
        spark.read.parquet(destination),
        SETTINGS,
    )

    assert result == {
        f"destination_{name}": audit.metric(
            value,
            "destination_aggregation",
        )
        for name, value in EXPECTED.items()
    }
