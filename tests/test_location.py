########################################################################
#
# Author:              jcorrenti
# Initialization Date: 20261211
# Description:         Tests for physical location resolution.
#
########################################################################

import pytest

from data_engineering_core import location


@pytest.mark.parametrize(
    ("root", "relative", "expected"),
    [
        (
            "/Volumes/sandbox",
            "bronze/source_files/data.csv",
            "/Volumes/sandbox/bronze/source_files/data.csv",
        ),
        (
            "/Volumes/sandbox/",
            "bronze/data.csv",
            "/Volumes/sandbox/bronze/data.csv",
        ),
        (
            "s3://research-bucket",
            "bronze/data.csv",
            "s3://research-bucket/bronze/data.csv",
        ),
        (
            "abfss://data@account.dfs.core.windows.net",
            "bronze/data.csv",
            "abfss://data@account.dfs.core.windows.net/bronze/data.csv",
        ),
    ],
)
def test_file_location(root, relative, expected):
    assert location.file(root, relative) == expected


@pytest.mark.parametrize(
    ("catalog", "logical", "expected"),
    [
        ("sandbox", "bronze.breeds", "sandbox.bronze.breeds"),
        (
            "pigeon_research",
            "silver.measurements",
            "pigeon_research.silver.measurements",
        ),
    ],
)
def test_table_location(catalog, logical, expected):
    assert location.table(catalog, logical) == expected
