"""
SonicLens — iTunes API Blueprint
==================================
Endpoints:
  GET  /api/v1/itunes/status          — always configured (no auth needed)
  GET  /api/v1/itunes/search?q=...    — search iTunes tracks
  POST /api/v1/itunes/import          — import an iTunes track into DB
"""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from backend.database import get_session
from backend.services.itunes_service import ITunesService

itunes_bp = Blueprint("itunes", __name__, url_prefix="/itunes")

_itunes = ITunesService()


@itunes_bp.route("/status", methods=["GET"])
def status():
    """iTunes Search API needs no credentials — always ready."""
    return jsonify({
        "configured": True,
        "message": "iTunes Search API ready — no credentials required.",
    })


@itunes_bp.route("/search", methods=["GET"])
def search():
    """
    GET /api/v1/itunes/search?q=<query>&limit=20
    Searches iTunes and returns track metadata (no DB write).
    """
    q = request.args.get("q", "").strip()
    limit = request.args.get("limit", 20, type=int)
    if not q:
        return jsonify({"error": "q parameter required"}), 400
    try:
        results = _itunes.search_tracks(q, limit=min(limit, 50))
        return jsonify({"data": results, "count": len(results), "query": q})
    except Exception as e:
        current_app.logger.exception("iTunes search failed")
        return jsonify({"error": str(e)}), 500


@itunes_bp.route("/import", methods=["POST"])
def import_track():
    """
    POST /api/v1/itunes/import
    Body: { "itunes_id": "<iTunes track ID>" }

    Fetches track metadata from iTunes, persists to SonicLens DB,
    returns the saved track. Audio features will be null until
    Librosa analysis is triggered separately.
    """
    body = request.get_json(silent=True)
    if not body or not body.get("itunes_id"):
        return jsonify({"error": "itunes_id required"}), 400

    itunes_id = str(body["itunes_id"]).strip()
    try:
        with get_session() as session:
            track = _itunes.import_track(session, itunes_id)
        return jsonify({"data": track}), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        current_app.logger.exception("iTunes import failed")
        return jsonify({"error": str(e)}), 500
