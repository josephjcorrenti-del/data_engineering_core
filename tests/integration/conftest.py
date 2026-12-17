"""Shared local Spark integration test fixtures."""

import pytest


@pytest.fixture(scope="session")
def spark(tmp_path_factory):
    pytest.importorskip("pyspark")

    from pyspark.sql import SparkSession

    warehouse = tmp_path_factory.mktemp("spark_warehouse")

    session = (
        SparkSession.builder
        .master("local[4]")
        .appName("data_engineering_core_tests")
        .config("spark.driver.memory", "2g")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.sql.warehouse.dir", str(warehouse))
        .getOrCreate()
    )

    session.sparkContext.setLogLevel("ERROR")

    try:
        yield session
    finally:
        session.stop()
