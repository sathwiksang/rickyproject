"""
SonicLens — Artists API Blueprint

List artists, retrieve style profiles, and trigger enrichment.
"""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from backend.database import get_session
from backend.models import Artist
from backend.services.enrichment import EnrichmentService
from backend.services.profile_service import ProfileService

artists_bp = Blueprint("artists", __name__, url_prefix="/artists")

_profile_service = ProfileService()
_enrichment_service = EnrichmentService()


@artists_bp.route("", methods=["GET"])
def list_artists():
    """GET /api/v1/artists — List all artists with track counts."""
    with get_session() as session:
        artists = session.query(Artist).order_by(Artist.name).all()
        data = [
            {
                "id": a.id,
                "name": a.name,
                "country": a.country,
                "image_url": a.image_url,
                "track_count": len(a.tracks),
                "analyzed_count": sum(1 for t in a.tracks if t.is_analyzed),
            }
            for a in artists
        ]
    return jsonify({"data": data})


@artists_bp.route("/<int:artist_id>", methods=["GET"])
def get_artist(artist_id: int):
    """GET /api/v1/artists/:id — Single artist detail."""
    with get_session() as session:
        artist = session.get(Artist, artist_id)
        if artist is None:
            return jsonify({"error": "Artist not found"}), 404
        return jsonify(
            {
                "data": {
                    "id": artist.id,
                    "name": artist.name,
                    "country": artist.country,
                    "bio": artist.bio,
                    "image_url": artist.image_url,
                    "track_count": len(artist.tracks),
                }
            }
        )


@artists_bp.route("/<int:artist_id>/profile", methods=["GET"])
def get_artist_profile(artist_id: int):
    """GET /api/v1/artists/:id/profile — Computed style profile."""
    with get_session() as session:
        profile = _profile_service.compute_artist_profile(session, artist_id)
        if profile is None:
            return jsonify({"error": "No analyzed tracks for this artist"}), 404
        return jsonify(
            {
                "data": {
                    "artist_id": profile.artist_id,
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


@artists_bp.route("/<int:artist_id>/enrich", methods=["POST"])
def enrich_artist(artist_id: int):
    """POST /api/v1/artists/:id/enrich — Fetch external metadata."""
    with get_session() as session:
        try:
            updates = _enrichment_service.enrich_artist(session, artist_id)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 404
        return jsonify({"data": {"updated_fields": updates}})
