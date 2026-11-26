import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_sqlite_mode_uses_app_data_dir(tmp_path: Path):
    env = os.environ.copy()
    env["FINANCIERA_DB_MODE"] = "sqlite"
    env["APP_DATA_DIR"] = str(tmp_path)
    env["PYTHONPATH"] = str(ROOT / "src")
    code = (
        "from core.config import db_config; "
        "print(db_config.url); print(db_config.is_sqlite); print(db_config.describe())"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    expected = f"sqlite:///{(tmp_path / 'financiera.db').as_posix()}"
    lines = result.stdout.strip().splitlines()
    assert lines[0] == expected
    assert lines[1] == "True"
    assert f"SQLite portable: {tmp_path / 'financiera.db'}" in lines[2]


def test_sqlite_mode_initializes_schema(tmp_path: Path):
    env = os.environ.copy()
    env["FINANCIERA_DB_MODE"] = "sqlite"
    env["APP_DATA_DIR"] = str(tmp_path)
    env["PYTHONPATH"] = str(ROOT / "src")
    code = (
        "from services.database import db_service; "
        "db_service.initialize_schema(); "
        "print(db_service.test_connection())"
    )
    subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert (tmp_path / "financiera.db").is_file()
