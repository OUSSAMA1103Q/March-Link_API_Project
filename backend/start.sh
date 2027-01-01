#!/usr/bin/env bash
# Render start script. Apply Alembic revisions, then serve the API.
# Local flask run still uses db.create_all() and does not need this script.
set -euo pipefail
flask --app app db upgrade
exec gunicorn --bind "0.0.0.0:${PORT:-10000}" app:app
