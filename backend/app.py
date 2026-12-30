from flask import Flask
from flask_cors import CORS
from flasgger import Swagger
from dotenv import load_dotenv
import os

from db import db, migrate, jwt
from models.user import User
from models.logistics_request import LogisticsRequest
from models.notification import Notification
from models.building import Building
from models.habata import Habata
from schema_utils import ensure_assignment_columns
from seed_admin import seed_admin_from_env
from seed_resources import seed_placeholder_resources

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


def create_app():
    app = Flask(__name__)

    # Configuration
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret")
    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "jwt-secret")
    database_url = _normalize_database_url(
        os.getenv("DATABASE_URL", "sqlite:///marchelink.db")
    )
    _ensure_sqlite_directory(database_url)
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = False  # change later for production

    # Extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    CORS(app)

    # Swagger
    Swagger(app, template={
        "info": {
            "title": "MarchéLink API",
            "description": (
                "Wholesale Market Logistics Coordination API — Bir El Kassaa. "
                "Status transitions and notification messages in this MVP are assumptions and still need market validation. "
                "Building numbers and map positions are placeholders. Habata names and phones are fake."
            ),
            "version": "0.4.0"
        },
        "securityDefinitions": {
            "Bearer": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header",
                "description": "JWT Authorization header using the Bearer scheme. Example: \"Bearer {token}\""
            }
        }
    })

    # Blueprints
    from resources.auth import auth_bp
    from resources.requests import requests_bp
    from resources.admin import admin_bp
    from resources.notifications import notifications_bp
    from resources.catalog import catalog_bp
    from resources.weather import weather_bp
    from resources.holidays import holidays_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(requests_bp, url_prefix="/api/requests")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(notifications_bp, url_prefix="/api/notifications")
    app.register_blueprint(catalog_bp, url_prefix="/api")
    app.register_blueprint(weather_bp, url_prefix="/api")
    app.register_blueprint(holidays_bp, url_prefix="/api/admin")

    @app.cli.command("seed-admin")
    def seed_admin_command():
        """Create or update the local admin from ADMIN_EMAIL and ADMIN_PASSWORD."""
        db.create_all()
        user, created = seed_admin_from_env()
        action = "created" if created else "updated"
        print(f"Admin {action}: {user.email}")

    with app.app_context():
        db.create_all()
        ensure_assignment_columns()
        seed_placeholder_resources()
        if os.getenv("ADMIN_EMAIL") and os.getenv("ADMIN_PASSWORD"):
            seed_admin_from_env()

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
    app.run(debug=True)
