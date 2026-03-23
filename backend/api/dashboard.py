"""
SonicLens — Dashboard API Blueprint

Aggregation endpoints that power the frontend dashboard and
Power BI visualizations.
"""

from __future__ import annotations

from flask import Blueprint, jsonify

from sqlalchemy import func, case
from backend.database import get_session
from backend.models import (
    Artist,
    AudioFeatures,
    Genre,
    Track,
    track_genres,
)

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")

KEY_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


@dashboard_bp.route("/overview", methods=["GET"])
def overview():
    """
    GET /api/v1/dashboard/overview

    High-level KPIs: total tracks, analyzed, artists, genres,
    average tempo, average loudness.
    """
    with get_session() as session:
        total_tracks = session.query(func.count(Track.id)).scalar() or 0
        analyzed_tracks = (
            session.query(func.count(Track.id))
            .filter(Track.is_analyzed.is_(True))
            .scalar()
            or 0
        )
        total_artists = session.query(func.count(Artist.id)).scalar() or 0
        total_genres = session.query(func.count(Genre.id)).scalar() or 0

        avg_tempo = (
            session.query(func.avg(AudioFeatures.tempo)).scalar()
        )
        avg_loudness = (
            session.query(func.avg(AudioFeatures.loudness_mean)).scalar()
        )
        avg_energy = (
            session.query(func.avg(AudioFeatures.energy)).scalar()
        )

    return jsonify(
        {
            "data": {
                "total_tracks": total_tracks,
                "analyzed_tracks": analyzed_tracks,
                "total_artists": total_artists,
                "total_genres": total_genres,
                "avg_tempo": round(avg_tempo, 2) if avg_tempo else None,
                "avg_loudness": round(avg_loudness, 2) if avg_loudness else None,
                "avg_energy": round(avg_energy, 8) if avg_energy else None,
            }
        }
    )


@dashboard_bp.route("/distributions", methods=["GET"])
def distributions():
    """
    GET /api/v1/dashboard/distributions

    Feature distribution data for histogram rendering:
    tempo buckets, key distribution, loudness histogram, energy spread.
    """
    with get_session() as session:
        features = session.query(AudioFeatures).all()

        if not features:
            return jsonify({"data": {"tempo": [], "key": [], "loudness": [], "energy": []}})

        # Tempo histogram (10 BPM buckets)
        tempos = [f.tempo for f in features if f.tempo is not None]
        tempo_buckets = _histogram(tempos, bin_width=10, label_fmt="{:.0f}")

        # Key distribution
        key_counts: dict[str, int] = {k: 0 for k in KEY_NAMES}
        for f in features:
            if f.key is not None and 0 <= f.key <= 11:
                key_counts[KEY_NAMES[f.key]] += 1
        key_dist = [{"key": k, "count": v} for k, v in key_counts.items()]

        # Loudness histogram (5 dB buckets)
        loudness_vals = [f.loudness_mean for f in features if f.loudness_mean is not None]
        loudness_buckets = _histogram(loudness_vals, bin_width=5, label_fmt="{:.0f}")

        # Energy histogram
        energy_vals = [f.energy for f in features if f.energy is not None]
        energy_buckets = _histogram(energy_vals, bin_width=0.01, label_fmt="{:.2f}")

    return jsonify(
        {
            "data": {
                "tempo": tempo_buckets,
                "key": key_dist,
                "loudness": loudness_buckets,
                "energy": energy_buckets,
            }
        }
    )


@dashboard_bp.route("/trends", methods=["GET"])
def trends():
    """
    GET /api/v1/dashboard/trends

    Average features grouped by release year for trend visualization.
    """
    with get_session() as session:
        rows = (
            session.query(
                Track.release_year,
                func.avg(AudioFeatures.tempo).label("avg_tempo"),
                func.avg(AudioFeatures.loudness_mean).label("avg_loudness"),
                func.avg(AudioFeatures.energy).label("avg_energy"),
                func.avg(AudioFeatures.brightness).label("avg_brightness"),
                func.count(Track.id).label("track_count"),
            )
            .join(AudioFeatures, AudioFeatures.track_id == Track.id)
            .filter(Track.release_year.isnot(None))
            .group_by(Track.release_year)
            .order_by(Track.release_year)
            .all()
        )

        data = [
            {
                "year": r.release_year,
                "avg_tempo": round(r.avg_tempo, 2) if r.avg_tempo else None,
                "avg_loudness": round(r.avg_loudness, 2) if r.avg_loudness else None,
                "avg_energy": round(r.avg_energy, 6) if r.avg_energy else None,
                "avg_brightness": round(r.avg_brightness, 6) if r.avg_brightness else None,
                "track_count": r.track_count,
            }
            for r in rows
        ]

    return jsonify({"data": data})


@dashboard_bp.route("/genre-comparison", methods=["GET"])
def genre_comparison():
    """
    GET /api/v1/dashboard/genre-comparison

    Average features per genre for radar/bar chart comparisons.
    """
    with get_session() as session:
        rows = (
            session.query(
                Genre.name,
                func.avg(AudioFeatures.tempo).label("avg_tempo"),
                func.avg(AudioFeatures.loudness_mean).label("avg_loudness"),
                func.avg(AudioFeatures.energy).label("avg_energy"),
                func.avg(AudioFeatures.brightness).label("avg_brightness"),
                func.avg(AudioFeatures.warmth).label("avg_warmth"),
                func.count(Track.id).label("track_count"),
            )
            .join(track_genres, Genre.id == track_genres.c.genre_id)
            .join(Track, Track.id == track_genres.c.track_id)
            .join(AudioFeatures, AudioFeatures.track_id == Track.id)
            .group_by(Genre.name)
            .order_by(Genre.name)
            .all()
        )

        data = [
            {
                "genre": r.name,
                "avg_tempo": round(r.avg_tempo, 2) if r.avg_tempo else None,
                "avg_loudness": round(r.avg_loudness, 2) if r.avg_loudness else None,
                "avg_energy": round(r.avg_energy, 6) if r.avg_energy else None,
                "avg_brightness": round(r.avg_brightness, 6) if r.avg_brightness else None,
                "avg_warmth": round(r.avg_warmth, 6) if r.avg_warmth else None,
                "track_count": r.track_count,
            }
            for r in rows
        ]

    return jsonify({"data": data})


# --------------------------------------------------------------------------
# Utility
# --------------------------------------------------------------------------

def _histogram(
    values: list[float],
    bin_width: float,
    label_fmt: str = "{:.1f}",
) -> list[dict]:
    """Build a simple histogram as a list of {bucket, count} dicts."""
    if not values:
        return []

    min_val = min(values)
    max_val = max(values)
    buckets: dict[float, int] = {}

    for v in values:
        bucket = int((v - min_val) / bin_width) * bin_width + min_val
        buckets[bucket] = buckets.get(bucket, 0) + 1

    return [
        {"bucket": label_fmt.format(b), "count": c}
        for b, c in sorted(buckets.items())
    ]
