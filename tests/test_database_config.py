import os
import subprocess
import sys
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run_database_check(value=None):

    env = os.environ.copy()

    env.pop("SQLITE_DB_PATH", None)

    if value is not None:
        env["SQLITE_DB_PATH"] = str(value)

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from backend.database.database "
                "import DATABASE_PATH; "
                "print(DATABASE_PATH)"
            )
        ],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True
    )

    return Path(result.stdout.strip())


@pytest.mark.parametrize("value", [None, "", "   "])
def test_default_database_path(value):

    assert run_database_check(value) == (
        PROJECT_ROOT / "techwatch.db"
    )


def test_absolute_database_path(tmp_path):

    expected = tmp_path / "custom.db"

    assert run_database_check(expected) == (
        expected.resolve()
    )


def test_relative_database_path():

    expected = PROJECT_ROOT / "custom.db"

    assert run_database_check("custom.db") == (
        expected.resolve()
    )


def test_database_parent_directory_creation(tmp_path):

    expected = (
        tmp_path / "storage" / "sqlite" / "test.db"
    )

    assert not expected.parent.exists()

    assert run_database_check(expected) == (
        expected.resolve()
    )

    assert expected.parent.is_dir()

    assert not expected.exists()
