from flask import Flask
from flask_cors import CORS
from flasgger import Swagger
from dotenv import load_dotenv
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
    database_url = _normalize_database_url(
        os.getenv("DATABASE_URL", "sqlite:///marchelink.db")
    )
    _ensure_sqlite_directory(database_url)
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = JWT_ACCESS_TOKEN_EXPIRES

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
    if not _running_flask_db_command():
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

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=False)
