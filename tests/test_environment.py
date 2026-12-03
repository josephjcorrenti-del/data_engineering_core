"""Tests for environment selection."""

import pytest

from data_engineering_core.environment import resolve_environment


def test_resolve_development_environment():
    assert resolve_environment("dev", ["dev", "prod"]) == "dev"


def test_resolve_production_environment():
    assert resolve_environment("prod", ["dev", "prod"]) == "prod"


def test_resolve_custom_environment():
    assert resolve_environment("qa", ["qa", "staging"]) == "qa"


def test_reject_unknown_environment():
    with pytest.raises(ValueError, match="Unknown environment"):
        resolve_environment("unknown", ["dev", "prod"])


def test_reject_missing_environment():
    with pytest.raises(ValueError, match="explicitly selected"):
        resolve_environment(None, ["dev", "prod"])


@pytest.mark.parametrize("environment", ["", " ", "\t"])
def test_reject_empty_environment(environment):
    with pytest.raises(ValueError, match="explicitly selected"):
        resolve_environment(environment, ["dev", "prod"])


def test_reject_environment_when_none_available():
    with pytest.raises(ValueError, match="Unknown environment"):
        resolve_environment("dev", [])
