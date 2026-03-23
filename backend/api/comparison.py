"""
SonicLens — Comparison API Blueprint

Side-by-side feature comparison for tracks and artists.
"""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.database import get_session
from backend.services.profile_service import ProfileService

comparison_bp = Blueprint("comparison", __name__, url_prefix="/compare")

_profile_service = ProfileService()


@comparison_bp.route("/tracks", methods=["POST"])
def compare_tracks():
    """
    POST /api/v1/compare/tracks
    Body: { "track_ids": [1, 2, 3] }
    """
    body = request.get_json(silent=True)
    if not body or "track_ids" not in body:
        return jsonify({"error": "track_ids array required"}), 400

    track_ids = body["track_ids"]
    if not isinstance(track_ids, list) or len(track_ids) < 2:
        return jsonify({"error": "At least 2 track IDs required"}), 400
    if len(track_ids) > 10:
        return jsonify({"error": "Maximum 10 tracks for comparison"}), 400

    with get_session() as session:
        results = _profile_service.compare_tracks(session, track_ids)

    return jsonify({"data": results, "count": len(results)})


@comparison_bp.route("/artists", methods=["POST"])
def compare_artists():
    """
    POST /api/v1/compare/artists
    Body: { "artist_ids": [1, 2] }
    """
    body = request.get_json(silent=True)
    if not body or "artist_ids" not in body:
        return jsonify({"error": "artist_ids array required"}), 400

    artist_ids = body["artist_ids"]
    if not isinstance(artist_ids, list) or len(artist_ids) < 2:
        return jsonify({"error": "At least 2 artist IDs required"}), 400

    with get_session() as session:
        results = _profile_service.compare_artists(session, artist_ids)

    return jsonify({"data": results, "count": len(results)})
