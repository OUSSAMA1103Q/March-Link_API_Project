import os
import subprocess
import sys


BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))


def _vercel_env(extra=None):
    env = os.environ.copy()
    env["VERCEL"] = "1"
    env["SECRET_KEY"] = "test-secret-vercel"
    env["JWT_SECRET_KEY"] = "test-jwt-vercel"
    env["PYTHONPATH"] = BACKEND
    env.pop("ADMIN_EMAIL", None)
    env.pop("ADMIN_PASSWORD", None)
    if extra:
        env.update(extra)
    return env


def test_vercel_refuses_missing_database_url(tmp_path):
    env = _vercel_env()
    env.pop("DATABASE_URL", None)
    result = subprocess.run(
        [sys.executable, "-c", "import app"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    combined = (result.stdout or "") + (result.stderr or "")
    assert "DATABASE_URL" in combined
    assert not (tmp_path / "marchelink.db").exists()


def test_vercel_refuses_sqlite_database_url(tmp_path):
    db_path = tmp_path / "vercel-sqlite.db"
    env = _vercel_env({"DATABASE_URL": "sqlite:///" + str(db_path)})
    result = subprocess.run(
        [sys.executable, "-c", "import app"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    combined = (result.stdout or "") + (result.stderr or "")
    assert "PostgreSQL" in combined or "SQLite" in combined
    assert not db_path.exists()


def test_vercel_import_does_not_create_schema_or_sqlite_file():
    postgres_url = os.environ.get(
        "POSTGRES_TEST_URL",
        "postgresql+psycopg2://marchelink:local-test-pass@127.0.0.1:5432/marchelink_test",
    )
    try:
        import psycopg2

        probe = psycopg2.connect(
            postgres_url.replace("postgresql+psycopg2://", "postgresql://")
        )
        probe.close()
    except Exception as exc:
        raise AssertionError(f"PostgreSQL is required for the Vercel host test: {exc}")

    reset = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import os\n"
                "os.environ.pop('VERCEL', None)\n"
                "from app import create_app\n"
                "from db import db\n"
                "app = create_app()\n"
                "with app.app_context():\n"
                "    db.drop_all()\n"
                "    db.session.execute(db.text('DROP TABLE IF EXISTS alembic_version'))\n"
                "    db.session.commit()\n"
            ),
        ],
        cwd=BACKEND,
        env={
            **os.environ,
            "DATABASE_URL": postgres_url.replace("postgresql+psycopg2://", "postgresql://"),
            "SECRET_KEY": "test-secret-vercel-reset",
            "JWT_SECRET_KEY": "test-jwt-vercel-reset",
            "PYTHONPATH": BACKEND,
        },
        capture_output=True,
        text=True,
    )
    assert reset.returncode == 0, (reset.stdout or "") + (reset.stderr or "")

    env = _vercel_env(
        {
            "DATABASE_URL": postgres_url.replace(
                "postgresql+psycopg2://", "postgresql://"
            )
        }
    )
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
                "assert 'users' not in tables\n"
                "assert app.config['SQLALCHEMY_ENGINE_OPTIONS']['pool_pre_ping'] is True\n"
                "from sqlalchemy.pool import NullPool\n"
                "assert app.config['SQLALCHEMY_ENGINE_OPTIONS']['poolclass'] is NullPool\n"
            ),
        ],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (result.stdout or "") + (result.stderr or "")
    assert not os.path.exists(os.path.join(BACKEND, "instance", "vercel-host.db"))


def test_google_verification_file_is_served(client):
    response = client.get("/google2ee7536e1921e8ec.html")
    assert response.status_code == 200
    assert response.data == b"google-site-verification: google2ee7536e1921e8ec.html"
