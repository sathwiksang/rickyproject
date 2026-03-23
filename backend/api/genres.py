"""
SonicLens — Genres API Blueprint
"""

from __future__ import annotations

from flask import Blueprint, jsonify

from backend.database import get_session
from backend.models import Genre
from backend.services.profile_service import ProfileService

genres_bp = Blueprint("genres", __name__, url_prefix="/genres")

_profile_service = ProfileService()


@genres_bp.route("", methods=["GET"])
def list_genres():
    """GET /api/v1/genres — List all genres with track counts."""
    with get_session() as session:
        genres = session.query(Genre).order_by(Genre.name).all()
        data = [
            {
                "id": g.id,
                "name": g.name,
                "parent_id": g.parent_id,
                "description": g.description,
                "track_count": len(g.tracks),
            }
            for g in genres
        ]
    return jsonify({"data": data})


@genres_bp.route("/<int:genre_id>/profile", methods=["GET"])
def get_genre_profile(genre_id: int):
    """GET /api/v1/genres/:id/profile — Aggregated style profile for a genre."""
    with get_session() as session:
        profile = _profile_service.compute_genre_profile(session, genre_id)
        if profile is None:
            return jsonify({"error": "No analyzed tracks for this genre"}), 404
        return jsonify(
            {
                "data": {
                    "genre_id": profile.genre_id,
                    "avg_tempo": profile.avg_tempo,
                    "avg_loudness": profile.avg_loudness,
                    "avg_energy": profile.avg_energy,
                    "avg_brightness": profile.avg_brightness,
                    "avg_warmth": profile.avg_warmth,
                    "dominant_key": profile.dominant_key,
                    "dominant_mode": profile.dominant_mode,
                    "track_count": profile.track_count,
                    "computed_at": profile.computed_at.isoformat(),
                }
            }
        )
