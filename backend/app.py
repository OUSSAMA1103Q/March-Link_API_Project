from flask import Flask, Response
from flask_cors import CORS
from flasgger import Swagger
from dotenv import load_dotenv
from sqlalchemy.pool import NullPool
from werkzeug.middleware.proxy_fix import ProxyFix
import os
import sys

from db import db, migrate, jwt
from models.user import User
from models.logistics_request import LogisticsRequest
from models.notification import Notification
from models.building import Building
from models.habata import Habata
from models.oauth_login import OAuthLoginAttempt, OAuthPendingLogin
from models.market_section import MarketSection
from models.product import CatalogUnit, Product
from models.stock import StockBalance, StockMovement, StockReservation, StockReservationLine
from schema_utils import (
    ensure_assignment_columns,
    ensure_google_oauth_columns,
    ensure_stock_columns,
)
from seed_admin import seed_admin_from_env
from seed_resources import seed_placeholder_resources
from security_config import (
    JWT_ACCESS_TOKEN_EXPIRES,
    JWT_ACCESS_TOKEN_HOURS,
    cors_origins,
    require_app_secrets,
)

load_dotenv()


class HostedDatabaseError(RuntimeError):
    """Raised when a hosted run is missing a usable PostgreSQL URL."""


def _running_on_vercel():
    """True on Vercel. The platform sets VERCEL=1."""
    return (os.getenv("VERCEL") or "").strip() == "1"


def _normalize_database_url(url):
    """Normalize database URLs used by local and hosted runs.

    This project installs psycopg2-binary, so plain postgres URLs are pointed
    at that driver. Some hosts still emit postgres://.
    Flask-SQLAlchemy already stores relative SQLite files under instance/, so
    sqlite:///instance/marchelink.db would otherwise become instance/instance/.
    """
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://") :]
    if url.startswith("sqlite:///instance/"):
        return "sqlite:///" + url[len("sqlite:///instance/") :]
    return url


def _ensure_sqlite_directory(url):
    """Create the parent folder for an absolute SQLite file URL."""
    if not url.startswith("sqlite:////"):
        return
    db_path = "/" + url[len("sqlite:////") :]
    if not db_path or db_path.startswith("/:memory:"):
        return
    directory = os.path.dirname(db_path)
    if directory:
        os.makedirs(directory, exist_ok=True)


_FLASK_DB_COMMANDS = {
    "branches",
    "check",
    "current",
    "downgrade",
    "edit",
    "heads",
    "history",
    "init",
    "merge",
    "migrate",
    "revision",
    "show",
    "stamp",
    "upgrade",
}


def _database_url_for_runtime():
    """Return the SQLAlchemy URL for this process.

    Local runs still default to SQLite. Vercel must use the Neon pooled
    PostgreSQL URL from DATABASE_URL. A missing or SQLite URL is refused so
    the function never writes a local database file.
    """
    raw = os.getenv("DATABASE_URL")
    if _running_on_vercel():
        if raw is None or not str(raw).strip():
            raise HostedDatabaseError(
                "DATABASE_URL must be set to the Neon pooled PostgreSQL URL on Vercel."
            )
        url = _normalize_database_url(str(raw).strip())
        if not url.startswith("postgresql"):
            raise HostedDatabaseError(
                "DATABASE_URL on Vercel must be a PostgreSQL URL. SQLite is not used."
            )
        return url
    return _normalize_database_url(raw or "sqlite:///marchelink.db")


def _engine_options(database_url):
    """Keep hosted Postgres connections short-lived and able to recover."""
    if not database_url.startswith("postgresql"):
        return {}
    options = {"pool_pre_ping": True}
    if _running_on_vercel():
        # Neon already pools. Do not keep a process-local SQLAlchemy pool
        # across serverless instances.
        options["poolclass"] = NullPool
    return options


def _running_flask_db_command():
    """True when Flask-Migrate is applying or creating revisions.

    Local `flask run` still uses db.create_all(). `flask db upgrade` must see
    an empty database so the initial revision can create the current tables.
    """
    args = sys.argv[1:]
    if "db" not in args:
        return False
    index = args.index("db")
    return index + 1 < len(args) and args[index + 1] in _FLASK_DB_COMMANDS


def create_app():
    app = Flask(__name__)

    secret_key, jwt_secret_key = require_app_secrets()
    app.config["SECRET_KEY"] = secret_key
    app.config["JWT_SECRET_KEY"] = jwt_secret_key
    database_url = _database_url_for_runtime()
    if not _running_on_vercel():
        _ensure_sqlite_directory(database_url)
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    engine_options = _engine_options(database_url)
    if engine_options:
        app.config["SQLALCHEMY_ENGINE_OPTIONS"] = engine_options
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = JWT_ACCESS_TOKEN_EXPIRES
    # JWT auth does not use Flask sessions. Keep the default signed-cookie
    # session interface and never configure a filesystem session store.
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    if _running_on_vercel():
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    # Extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    CORS(
        app,
        origins=cors_origins(),
        allow_headers=["Content-Type", "Authorization"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    )

    # Swagger
    Swagger(app, template={
        "info": {
            "title": "MarchéLink API",
            "description": (
                "Wholesale Market Logistics Coordination API — Bir El Kassaa. "
                "Status transitions, notification messages, stock rules, and habata workload in this MVP are assumptions and still need market validation. "
                "Building numbers and map positions are placeholders. Habata names and phones are fake. "
                "Catalogue-linked requests can move admin stock. Buyers and sellers can list catalogue names and units. Stock quantities stay admin-only. "
                "Habata occupancy is workload-based. Buildings stay exclusive while a scheduled or in-progress request holds them. "
                f"Access tokens expire after {JWT_ACCESS_TOKEN_HOURS} hours. "
                "CORS allows the local frontend origins http://127.0.0.1:8080 and http://localhost:8080, "
                "plus any extra origins listed in CORS_ORIGINS. "
                "Login and register are rate-limited to 20 attempts per IP per 15 minutes. "
                "Register requires a password of at least 8 characters, a basic email format, "
                "and field lengths that match the stored models. "
                "Request quantity must be a finite number greater than 0. "
                "Invalid input returns 400. Disabled accounts are rejected on authenticated routes."
            ),
            "version": "0.4.0"
        },
        "securityDefinitions": {
            "Bearer": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header",
                "description": (
                    "JWT Authorization header using the Bearer scheme. "
                    f"Example: \"Bearer {{token}}\". Access tokens expire after {JWT_ACCESS_TOKEN_HOURS} hours."
                )
            }
        }
    })

    # Blueprints
    from resources.auth import auth_bp
    from resources.oauth import oauth_bp
    from resources.requests import requests_bp
    from resources.admin import admin_bp
    from resources.notifications import notifications_bp
    from resources.catalog import catalog_bp
    from resources.weather import weather_bp
    from resources.holidays import holidays_bp
    from resources.inventory import inventory_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(oauth_bp, url_prefix="/api/auth")
    app.register_blueprint(requests_bp, url_prefix="/api/requests")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(notifications_bp, url_prefix="/api/notifications")
    app.register_blueprint(catalog_bp, url_prefix="/api")
    app.register_blueprint(weather_bp, url_prefix="/api")
    app.register_blueprint(holidays_bp, url_prefix="/api/admin")
    app.register_blueprint(inventory_bp, url_prefix="/api")

    @app.cli.command("seed-admin")
    def seed_admin_command():
        """Create or update the local admin from ADMIN_EMAIL and ADMIN_PASSWORD."""
        db.create_all()
        user, created = seed_admin_from_env()
        action = "created" if created else "updated"
        print(f"Admin {action}: {user.email}")

    # Local start still creates missing tables with db.create_all().
    # Flask-Migrate commands skip that bootstrap so `flask db upgrade` can
    # create the schema on a clean SQLite database.
    # Vercel does not create tables, alter columns, seed rows, or run
    # migrations on import or on a cold start. The owner runs migrations
    # as a separate step after backing up Neon.
    if not _running_flask_db_command() and not _running_on_vercel():
        with app.app_context():
            db.create_all()
            ensure_assignment_columns()
            ensure_google_oauth_columns()
            ensure_stock_columns()
            seed_placeholder_resources()
            if os.getenv("ADMIN_EMAIL") and os.getenv("ADMIN_PASSWORD"):
                try:
                    seed_admin_from_env()
                except RuntimeError as exc:
                    print(f"Admin seed skipped: {exc}")

    @app.route("/")
    def index():
        """
        API status
        ---
        tags:
          - Status
        responses:
          200:
            description: API is running and points to the Swagger docs
        """
        return {
            "message": "MarchéLink API is running",
            "docs": "/apidocs",
            "version": "0.4.0"
        }

    @app.route("/google2ee7536e1921e8ec.html")
    def google_site_verification():
        """Serve the Search Console HTML verification file unchanged."""
        path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "google2ee7536e1921e8ec.html",
        )
        with open(path, "rb") as handle:
            body = handle.read()
        return Response(body, status=200, content_type="text/html; charset=utf-8")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=False)
