"""Tests for automatic AI activation configuration."""

from unittest.mock import Mock

import pytest

from backend.integration import automatic_analysis


@pytest.fixture(autouse=True)
def isolate_environment(monkeypatch):

    monkeypatch.delenv(
        "AI_AUTO_ANALYSIS_ENABLED",
        raising=False,
    )

    monkeypatch.setattr(
        automatic_analysis,
        "load_dotenv",
        Mock(return_value=False),
    )


def test_auto_analysis_disabled_by_default():

    assert (
        automatic_analysis.get_auto_analysis_enabled()
        is False
    )


@pytest.mark.parametrize(
    "value",
    ["true", "1", "yes", "TRUE", " Yes "],
)
def test_auto_analysis_enabled(
    monkeypatch, value
):

    monkeypatch.setenv(
        "AI_AUTO_ANALYSIS_ENABLED",
        value,
    )

    assert (
        automatic_analysis.get_auto_analysis_enabled()
        is True
    )


@pytest.mark.parametrize(
    "value",
    ["false", "0", "no", "FALSE", " No "],
)
def test_auto_analysis_disabled(
    monkeypatch, value
):

    monkeypatch.setenv(
        "AI_AUTO_ANALYSIS_ENABLED",
        value,
    )

    assert (
        automatic_analysis.get_auto_analysis_enabled()
        is False
    )


@pytest.mark.parametrize(
    "value",
    ["invalid", "", "2", "-1", "enabled"],
)
def test_invalid_auto_analysis_configuration(
    monkeypatch, value
):

    monkeypatch.setenv(
        "AI_AUTO_ANALYSIS_ENABLED",
        value,
    )

    with pytest.raises(
        ValueError,
        match="AI_AUTO_ANALYSIS_ENABLED",
    ):

        automatic_analysis.get_auto_analysis_enabled()


def test_loads_project_environment():

    automatic_analysis.get_auto_analysis_enabled()

    automatic_analysis.load_dotenv.assert_called_once_with(
        dotenv_path=automatic_analysis.ENV_FILE,
        override=False,
    )


def test_environment_loading_can_be_disabled():

    automatic_analysis.get_auto_analysis_enabled(
        load_environment=False,
    )

    automatic_analysis.load_dotenv.assert_not_called()
