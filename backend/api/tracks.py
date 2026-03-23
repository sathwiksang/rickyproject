"""
SonicLens — Tracks API Blueprint

Provides CRUD operations for tracks and triggers feature extraction
on demand. All responses follow a consistent JSON envelope.
"""

from __future__ import annotations

import os
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request

from backend.database import get_session
from backend.models import Album, Artist, AudioFeatures, Genre, Track, track_genres
from backend.services.feature_service import FeatureService

tracks_bp = Blueprint("tracks", __name__, url_prefix="/tracks")

_feature_service = FeatureService()


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def _track_to_dict(track: Track, *, include_features: bool = False) -> dict:
    """Serialize a Track ORM instance to a JSON-safe dict."""
    data = {
        "id": track.id,
        "title": track.title,
        "artist_id": track.artist_id,
        "artist_name": track.artist.name if track.artist else None,
        "album_id": track.album_id,
        "album_title": track.album.title if track.album else None,
        "duration_seconds": track.duration_seconds,
        "release_year": track.release_year,
        "genres": [g.name for g in track.genres],
        "is_analyzed": track.is_analyzed,
        "created_at": track.created_at.isoformat(),
    }

    if include_features and track.audio_features:
        af = track.audio_features
        data["features"] = {
            "tempo": af.tempo,
            "key": af.key,
            "key_name": af.key_name,
            "mode": af.mode,
            "loudness_mean": af.loudness_mean,
            "loudness_std": af.loudness_std,
            "dynamic_range": af.dynamic_range,
            "energy": af.energy,
            "brightness": af.brightness,
            "warmth": af.warmth,
            "beat_strength": af.beat_strength,
            "tempo_stability": af.tempo_stability,
            "zero_crossing_rate": af.zero_crossing_rate,
            "analyzed_at": af.analyzed_at.isoformat(),
        }

    if include_features and track.spectral_features:
        sf = track.spectral_features
        data["spectral"] = {
            "centroid_mean": sf.spectral_centroid_mean,
            "bandwidth_mean": sf.spectral_bandwidth_mean,
            "rolloff_mean": sf.spectral_rolloff_mean,
            "contrast_mean": sf.spectral_contrast_mean,
            "flatness_mean": sf.spectral_flatness_mean,
            "mfcc_means": sf.get_mfcc_means_list(),
            "chroma_mean": sf.get_chroma_vector(),
        }

    return data


# --------------------------------------------------------------------------
# Endpoints
# --------------------------------------------------------------------------

@tracks_bp.route("", methods=["GET"])
def list_tracks():
    """
    GET /api/v1/tracks?page=1&per_page=25&artist_id=&genre=&analyzed=

    Paginated track listing with optional filters.
    """
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 25, type=int), 100)
    artist_id = request.args.get("artist_id", type=int)
    genre_name = request.args.get("genre", type=str)
    analyzed_only = request.args.get("analyzed", type=str)
    include_features_param = request.args.get("include_features", "false").lower() in ("true", "1")

    with get_session() as session:
        query = session.query(Track)

        if artist_id:
            query = query.filter(Track.artist_id == artist_id)
        if genre_name:
            query = query.join(Track.genres).filter(Genre.name.ilike(f"%{genre_name}%"))
        if analyzed_only and analyzed_only.lower() in ("true", "1"):
            query = query.filter(Track.is_analyzed.is_(True))

        total = query.count()
        tracks = (
            query.order_by(Track.created_at.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )

        return jsonify(
            {
                "data": [_track_to_dict(t, include_features=include_features_param) for t in tracks],
                "meta": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "total_pages": (total + per_page - 1) // per_page,
                },
            }
        )


@tracks_bp.route("/<int:track_id>", methods=["GET"])
def get_track(track_id: int):
    """GET /api/v1/tracks/:id — Single track with full features."""
    with get_session() as session:
        track = session.get(Track, track_id)
        if track is None:
            return jsonify({"error": "Track not found"}), 404
        return jsonify({"data": _track_to_dict(track, include_features=True)})


@tracks_bp.route("", methods=["POST"])
def create_track():
    """
    POST /api/v1/tracks

    Body: { title, artist_name, album_title?, release_year?, genre_names?: [] }
    Creates artist/album/genre records as needed.
    """
    body = request.get_json(silent=True)
    if not body:
        return jsonify({"error": "Request body required"}), 400

    title = body.get("title", "").strip()
    artist_name = body.get("artist_name", "").strip()
    if not title or not artist_name:
        return jsonify({"error": "title and artist_name are required"}), 400

    with get_session() as session:
        # Upsert artist
        artist = session.query(Artist).filter_by(name=artist_name).first()
        if artist is None:
            artist = Artist(name=artist_name)
            session.add(artist)
            session.flush()

        # Upsert album (optional)
        album = None
        album_title = body.get("album_title", "").strip()
        if album_title:
            album = (
                session.query(Album)
                .filter_by(title=album_title, artist_id=artist.id)
                .first()
            )
            if album is None:
                album = Album(title=album_title, artist_id=artist.id)
                session.add(album)
                session.flush()

        # Create track
        track = Track(
            title=title,
            artist_id=artist.id,
            album_id=album.id if album else None,
            release_year=body.get("release_year"),
            file_path=body.get("file_path"),
        )
        session.add(track)
        session.flush()

        # Attach genres
        for gname in body.get("genre_names", []):
            gname = gname.strip()
            if not gname:
                continue
            genre = session.query(Genre).filter_by(name=gname).first()
            if genre is None:
                genre = Genre(name=gname)
                session.add(genre)
                session.flush()
            track.genres.append(genre)

        session.flush()
        result = _track_to_dict(track)

    return jsonify({"data": result}), 201


@tracks_bp.route("/<int:track_id>", methods=["DELETE"])
def delete_track(track_id: int):
    """DELETE /api/v1/tracks/:id — Remove a track and cascaded features."""
    with get_session() as session:
        track = session.get(Track, track_id)
        if track is None:
            return jsonify({"error": "Track not found"}), 404
        session.delete(track)
        return jsonify({"message": f"Track {track_id} deleted"}), 200


@tracks_bp.route("/<int:track_id>/analyze", methods=["POST"])
def analyze_track(track_id: int):
    """POST /api/v1/tracks/:id/analyze — Trigger feature extraction."""
    with get_session() as session:
        try:
            features = _feature_service.analyze_track(session, track_id)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except FileNotFoundError as exc:
            return jsonify({"error": str(exc)}), 404

        track = session.get(Track, track_id)
        return jsonify({"data": _track_to_dict(track, include_features=True)})
