"""
SonicLens — Flask Application Factory

Creates and configures the Flask application, registers all API
blueprints, and initializes the database engine.

Usage:
    python -m backend.app          # Development server
    gunicorn backend.app:app       # Production (via app-level instance)
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from flask import Flask, jsonify
from flask_cors import CORS

# Ensure project root is on the path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import get_config
from backend.database import create_all_tables, init_engine
from backend.api.tracks import tracks_bp
from backend.api.artists import artists_bp
from backend.api.genres import genres_bp
from backend.api.comparison import comparison_bp
from backend.api.dashboard import dashboard_bp
from backend.api.spotify import spotify_bp
from backend.api.itunes import itunes_bp


def create_app() -> Flask:
    """
    Application factory.

    Configures logging, initializes the database, registers blueprints,
    and attaches error handlers.
    """
    cfg = get_config()

    # Logging
    logging.basicConfig(
        level=logging.DEBUG if getattr(cfg, "DEBUG", False) else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    app = Flask(__name__)
    app.config.from_object(cfg)

    # CORS — allow the React frontend and Power Apps to connect
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Database
    init_engine(cfg.SQLALCHEMY_DATABASE_URI, echo=getattr(cfg, "DEBUG", False))
    create_all_tables()

    # Ensure upload directory exists
    cfg.AUDIO_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # Register blueprints under the API prefix
    api_prefix = cfg.API_PREFIX
    app.register_blueprint(tracks_bp, url_prefix=f"{api_prefix}/tracks")
    app.register_blueprint(artists_bp, url_prefix=f"{api_prefix}/artists")
    app.register_blueprint(genres_bp, url_prefix=f"{api_prefix}/genres")
    app.register_blueprint(comparison_bp, url_prefix=f"{api_prefix}/compare")
    app.register_blueprint(dashboard_bp, url_prefix=f"{api_prefix}/dashboard")
    app.register_blueprint(spotify_bp, url_prefix=f"{api_prefix}/spotify")
    app.register_blueprint(itunes_bp, url_prefix=f"{api_prefix}/itunes")

    # Health check
    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "app": cfg.APP_NAME, "version": cfg.APP_VERSION})

    # Global error handlers
    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(500)
    def server_error(_):
        return jsonify({"error": "Internal server error"}), 500

    return app


# Module-level app instance for gunicorn / direct execution
app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
