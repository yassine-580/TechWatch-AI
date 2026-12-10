import pytest
from dotenv import load_dotenv

from frontend import frontend_env


def test_loads_project_env_outside_current_directory(monkeypatch, tmp_path):
    project_root = tmp_path / "project"
    project_root.mkdir()
    (project_root / ".env").write_text(
        "TECHWATCH_API_URL=http://api.invalid/custom\n",
        encoding="utf-8",
    )
    other_directory = tmp_path / "other"
    other_directory.mkdir()

    monkeypatch.setattr(frontend_env, "PROJECT_ROOT", project_root)
    monkeypatch.setattr(frontend_env, "load_dotenv", load_dotenv)
    monkeypatch.chdir(other_directory)
    monkeypatch.delenv("TECHWATCH_API_URL", raising=False)

    assert frontend_env.get_api_url() == "http://api.invalid/custom"


def test_system_environment_takes_priority_over_project_env(
    monkeypatch, tmp_path
):
    project_root = tmp_path / "project"
    project_root.mkdir()
    (project_root / ".env").write_text(
        "TECHWATCH_API_URL=http://api.invalid/project\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(frontend_env, "PROJECT_ROOT", project_root)
    monkeypatch.setattr(frontend_env, "load_dotenv", load_dotenv)
    monkeypatch.setenv("TECHWATCH_API_URL", "http://api.invalid/system")

    assert frontend_env.get_api_url() == "http://api.invalid/system"


def test_api_url_uses_default_when_unset(monkeypatch):
    monkeypatch.setattr(frontend_env, "load_dotenv", lambda *_args, **_kwargs: None)
    monkeypatch.delenv("TECHWATCH_API_URL", raising=False)

    assert frontend_env.get_api_url() == frontend_env.DEFAULT_API_URL


def test_api_url_rejects_blank_configuration(monkeypatch):
    monkeypatch.setattr(frontend_env, "load_dotenv", lambda *_args, **_kwargs: None)
    monkeypatch.setenv("TECHWATCH_API_URL", " ")

    with pytest.raises(ValueError, match="TECHWATCH_API_URL ne peut pas être vide"):
        frontend_env.get_api_url()


@pytest.mark.parametrize(
    "value",
    ["not a url", "ftp://api.invalid", "http://user:secret@api.invalid", "http://api.invalid/?token=x"],
)
def test_api_url_rejects_invalid_or_credential_bearing_urls(monkeypatch, value):
    monkeypatch.setattr(frontend_env, "load_dotenv", lambda *_args, **_kwargs: None)
    monkeypatch.setenv("TECHWATCH_API_URL", value)

    with pytest.raises(ValueError, match="URL HTTP valide"):
        frontend_env.get_api_url()


def test_api_url_trims_whitespace_and_trailing_slash(monkeypatch):
    monkeypatch.setattr(frontend_env, "load_dotenv", lambda *_args, **_kwargs: None)
    monkeypatch.setenv("TECHWATCH_API_URL", " https://api.invalid/custom/ ")

    assert frontend_env.get_api_url() == "https://api.invalid/custom"
