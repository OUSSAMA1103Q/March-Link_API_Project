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
    "market_sections",
    "catalog_units",
    "products",
    "stock_balances",
    "stock_reservations",
    "stock_reservation_lines",
    "stock_movements",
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
        assert "product_id" in request_columns
        assert "section_id" in request_columns
        assert "stock_state" in request_columns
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
                "assert 'market_sections' in tables\n"
                "assert 'products' in tables\n"
                "assert 'stock_balances' in tables\n"
                "assert 'stock_movements' in tables\n"
            ),
        ],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (result.stdout or "") + (result.stderr or "")
    assert db_path.exists()


def test_stock_migration_preserves_users_and_requests_and_can_downgrade(tmp_path):
    db_path = tmp_path / "populated-upgrade.db"
    env = _migration_env(db_path)
    first = subprocess.run(
        [sys.executable, "-m", "flask", "--app", "app", "db", "upgrade", "8f3c1a90b2d4"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert first.returncode == 0, (first.stdout or "") + (first.stderr or "")

    connection = sqlite3.connect(db_path)
    try:
        connection.execute(
            """
            INSERT INTO users (full_name, email, password_hash, role, is_active)
            VALUES ('Kept User', 'kept.user@example.test', 'hash', 'buyer', 1)
            """
        )
        user_id = connection.execute(
            "SELECT id FROM users WHERE email = 'kept.user@example.test'"
        ).fetchone()[0]
        connection.execute(
            """
            INSERT INTO logistics_requests
            (request_code, user_id, operation_type, product_name, quantity, expected_date, status)
            VALUES ('ML-KEEP-01', ?, 'bring', 'Tomatoes', 4, '2026-12-31', 'submitted')
            """,
            (user_id,),
        )
        connection.commit()
    finally:
        connection.close()

    upgraded = subprocess.run(
        [sys.executable, "-m", "flask", "--app", "app", "db", "upgrade"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert upgraded.returncode == 0, (upgraded.stdout or "") + (upgraded.stderr or "")

    connection = sqlite3.connect(db_path)
    try:
        user = connection.execute(
            "SELECT email, role FROM users WHERE email = 'kept.user@example.test'"
        ).fetchone()
        request_row = connection.execute(
            "SELECT request_code, product_name, product_id FROM logistics_requests WHERE request_code = 'ML-KEEP-01'"
        ).fetchone()
        tables = {
            row[0]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        assert user == ("kept.user@example.test", "buyer")
        assert request_row[0] == "ML-KEEP-01"
        assert request_row[1] == "Tomatoes"
        assert request_row[2] is None
        assert "stock_movements" in tables
    finally:
        connection.close()

    downgraded = subprocess.run(
        [sys.executable, "-m", "flask", "--app", "app", "db", "downgrade", "8f3c1a90b2d4"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert downgraded.returncode == 0, (downgraded.stdout or "") + (downgraded.stderr or "")
    connection = sqlite3.connect(db_path)
    try:
        user = connection.execute(
            "SELECT email FROM users WHERE email = 'kept.user@example.test'"
        ).fetchone()
        request_row = connection.execute(
            "SELECT request_code FROM logistics_requests WHERE request_code = 'ML-KEEP-01'"
        ).fetchone()
        tables = {
            row[0]
            for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        assert user == ("kept.user@example.test",)
        assert request_row == ("ML-KEEP-01",)
        assert "stock_movements" not in tables
    finally:
        connection.close()


def test_postgres_upgrade_on_populated_database():
    postgres_url = os.environ.get(
        "POSTGRES_MIGRATE_URL",
        "postgresql://marchelink:local-test-pass@127.0.0.1:5432/marchelink_migrate",
    )
    try:
        import psycopg2

        probe = psycopg2.connect(postgres_url)
        probe.close()
    except Exception as exc:
        raise AssertionError(f"PostgreSQL is required for the populated migration test: {exc}")

    env = os.environ.copy()
    env["DATABASE_URL"] = postgres_url
    env["SECRET_KEY"] = "test-secret-migrate-pg"
    env["JWT_SECRET_KEY"] = "test-jwt-migrate-pg"
    env["PYTHONPATH"] = BACKEND
    env.pop("ADMIN_EMAIL", None)
    env.pop("ADMIN_PASSWORD", None)

    reset = subprocess.run(
        [
            sys.executable,
            "-c",
            (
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
        env=env,
        capture_output=True,
        text=True,
    )
    assert reset.returncode == 0, (reset.stdout or "") + (reset.stderr or "")

    first = subprocess.run(
        [sys.executable, "-m", "flask", "--app", "app", "db", "upgrade", "8f3c1a90b2d4"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert first.returncode == 0, (first.stdout or "") + (first.stderr or "")

    import psycopg2

    connection = psycopg2.connect(postgres_url)
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO users (full_name, email, password_hash, role, is_active)
            VALUES ('Kept PG User', 'kept.pg@example.test', 'hash', 'seller', TRUE)
            RETURNING id
            """
        )
        user_id = cursor.fetchone()[0]
        cursor.execute(
            """
            INSERT INTO logistics_requests
            (request_code, user_id, operation_type, product_name, quantity, expected_date, status)
            VALUES ('ML-KEEP-PG', %s, 'collect', 'Sardines', 3, '2026-12-31', 'submitted')
            """,
            (user_id,),
        )
        connection.commit()
    finally:
        connection.close()

    upgraded = subprocess.run(
        [sys.executable, "-m", "flask", "--app", "app", "db", "upgrade"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert upgraded.returncode == 0, (upgraded.stdout or "") + (upgraded.stderr or "")

    connection = psycopg2.connect(postgres_url)
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT email, role FROM users WHERE email = 'kept.pg@example.test'")
        assert cursor.fetchone() == ("kept.pg@example.test", "seller")
        cursor.execute(
            "SELECT request_code, product_name, product_id FROM logistics_requests WHERE request_code = 'ML-KEEP-PG'"
        )
        row = cursor.fetchone()
        assert row[0] == "ML-KEEP-PG"
        assert row[1] == "Sardines"
        assert row[2] is None
        cursor.execute("SELECT to_regclass('stock_movements')")
        assert cursor.fetchone()[0] == "stock_movements"
    finally:
        connection.close()
