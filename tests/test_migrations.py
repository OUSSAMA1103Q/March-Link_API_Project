import os
import sqlite3
import subprocess
import sys


BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

EXPECTED_TABLES = {
    "users",
    "logistics_requests",
    "notifications",
    "buildings",
    "habata_teams",
    "oauth_login_attempts",
    "oauth_pending_logins",
    "alembic_version",
}


def _migration_env(db_path):
    env = os.environ.copy()
    env["DATABASE_URL"] = "sqlite:///" + str(db_path)
    env["SECRET_KEY"] = "test-secret-migrate"
    env["JWT_SECRET_KEY"] = "test-jwt-migrate"
    env["PYTHONPATH"] = BACKEND
    env.pop("ADMIN_EMAIL", None)
    env.pop("ADMIN_PASSWORD", None)
    return env


def test_flask_db_upgrade_creates_current_schema_on_clean_sqlite(tmp_path):
    db_path = tmp_path / "clean-upgrade.db"
    result = subprocess.run(
        [sys.executable, "-m", "flask", "--app", "app", "db", "upgrade"],
        cwd=BACKEND,
        env=_migration_env(db_path),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (result.stdout or "") + (result.stderr or "")
    assert db_path.exists()

    connection = sqlite3.connect(db_path)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        assert EXPECTED_TABLES.issubset(tables)
        request_columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(logistics_requests)")
        }
        assert "assigned_building_id" in request_columns
        assert "assigned_habata_id" in request_columns
        user_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(users)")
        }
        assert "password_hash" in user_columns
        assert "is_active" in user_columns
        assert "google_sub" in user_columns
        version = connection.execute("SELECT version_num FROM alembic_version").fetchone()
        assert version and version[0]
    finally:
        connection.close()


def test_clean_sqlite_start_still_uses_create_all(tmp_path):
    db_path = tmp_path / "clean-start.db"
    env = _migration_env(db_path)
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from app import app\n"
                "from db import db\n"
                "from sqlalchemy import inspect\n"
                "with app.app_context():\n"
                "    tables = set(inspect(db.engine).get_table_names())\n"
                "assert 'users' in tables\n"
                "assert 'buildings' in tables\n"
                "assert 'habata_teams' in tables\n"
                "assert 'logistics_requests' in tables\n"
                "assert 'notifications' in tables\n"
                "assert 'oauth_login_attempts' in tables\n"
                "assert 'oauth_pending_logins' in tables\n"
            ),
        ],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (result.stdout or "") + (result.stderr or "")
    assert db_path.exists()
