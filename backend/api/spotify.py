"""
SonicLens — Spotify API Blueprint
===================================
Endpoints:
  GET  /api/v1/spotify/status          — credential check
  GET  /api/v1/spotify/search?q=...    — search Spotify tracks
  POST /api/v1/spotify/import          — import a Spotify track into DB
"""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from backend.database import get_session
from backend.services.spotify_service import SpotifyService

spotify_bp = Blueprint("spotify", __name__, url_prefix="/spotify")

_spotify: SpotifyService | None = None


def _get_spotify() -> SpotifyService:
    global _spotify
    if _spotify is None:
        _spotify = SpotifyService(
            client_id=current_app.config.get("SPOTIFY_CLIENT_ID", ""),
            client_secret=current_app.config.get("SPOTIFY_CLIENT_SECRET", ""),
        )
    # Refresh credentials in case config changed
    _spotify._client_id = current_app.config.get("SPOTIFY_CLIENT_ID", "")
    _spotify._client_secret = current_app.config.get("SPOTIFY_CLIENT_SECRET", "")
    return _spotify


@spotify_bp.route("/status", methods=["GET"])
def status():
    """Check whether Spotify credentials are configured."""
    svc = _get_spotify()
    return jsonify({
        "configured": svc.configured,
        "message": (
            "Spotify credentials loaded." if svc.configured
            else "Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET in .env"
        ),
    })


@spotify_bp.route("/search", methods=["GET"])
def search():
    """
    GET /api/v1/spotify/search?q=<query>&limit=20
    Searches Spotify and returns track metadata (no import, no DB write).
    """
    q = request.args.get("q", "").strip()
    limit = request.args.get("limit", 20, type=int)
    if not q:
        return jsonify({"error": "q parameter required"}), 400
    try:
        results = _get_spotify().search_tracks(q, limit=min(limit, 50))
        return jsonify({"data": results, "count": len(results), "query": q})
    except RuntimeError as e:
        return jsonify({"error": str(e), "configured": False}), 503
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@spotify_bp.route("/import", methods=["POST"])
def import_track():
    """
    POST /api/v1/spotify/import
    Body: { "spotify_id": "<Spotify track ID>" }

    Fetches track metadata + audio features from Spotify,
    persists to SonicLens DB, returns the saved track.
    """
    body = request.get_json(silent=True)
    if not body or not body.get("spotify_id"):
        return jsonify({"error": "spotify_id required"}), 400

    spotify_id = body["spotify_id"].strip()
    try:
        with get_session() as session:
            track = _get_spotify().import_track(session, spotify_id)
        return jsonify({"data": track}), 201
    except RuntimeError as e:
        return jsonify({"error": str(e), "configured": False}), 503
    except Exception as e:
        current_app.logger.exception("Spotify import failed")
        return jsonify({"error": str(e)}), 500
