"""
SonicLens — Style Profiling Service

Computes aggregated style profiles for artists and genres by averaging
audio features across their analyzed tracks.
"""

from __future__ import annotations

import logging
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import (
    Artist,
    AudioFeatures,
    Genre,
    StyleProfile,
    Track,
    track_genres,
)

logger = logging.getLogger(__name__)


class ProfileService:
    """Builds and refreshes style profiles from aggregated track features."""

    # ------------------------------------------------------------------
    # Artist Profiles
    # ------------------------------------------------------------------

    def compute_artist_profile(
        self, session: Session, artist_id: int
    ) -> StyleProfile | None:
        """
        Aggregate all analyzed track features for an artist into a
        single style profile vector.

        Returns None if the artist has no analyzed tracks.
        """
        artist = session.get(Artist, artist_id)
        if artist is None:
            raise ValueError(f"Artist with id={artist_id} not found.")

        stmt = (
            select(AudioFeatures)
            .join(Track, AudioFeatures.track_id == Track.id)
            .where(Track.artist_id == artist_id, Track.is_analyzed.is_(True))
        )
        features_list = list(session.scalars(stmt))

        if not features_list:
            logger.info("No analyzed tracks for artist %d", artist_id)
            return None

        profile_data = self._aggregate_features(features_list)
        profile_data["artist_id"] = artist_id
        profile_data["genre_id"] = None

        return self._upsert_profile(
            session, artist_id=artist_id, genre_id=None, data=profile_data
        )

    # ------------------------------------------------------------------
    # Genre Profiles
    # ------------------------------------------------------------------

    def compute_genre_profile(
        self, session: Session, genre_id: int
    ) -> StyleProfile | None:
        """Aggregate features across all analyzed tracks tagged with a genre."""
        genre = session.get(Genre, genre_id)
        if genre is None:
            raise ValueError(f"Genre with id={genre_id} not found.")

        stmt = (
            select(AudioFeatures)
            .join(Track, AudioFeatures.track_id == Track.id)
            .join(track_genres, Track.id == track_genres.c.track_id)
            .where(track_genres.c.genre_id == genre_id, Track.is_analyzed.is_(True))
        )
        features_list = list(session.scalars(stmt))

        if not features_list:
            logger.info("No analyzed tracks for genre %d", genre_id)
            return None

        profile_data = self._aggregate_features(features_list)
        profile_data["artist_id"] = None
        profile_data["genre_id"] = genre_id

        return self._upsert_profile(
            session, artist_id=None, genre_id=genre_id, data=profile_data
        )

    # ------------------------------------------------------------------
    # Comparison
    # ------------------------------------------------------------------

    def compare_tracks(
        self, session: Session, track_ids: list[int]
    ) -> list[dict[str, Any]]:
        """
        Return side-by-side feature dictionaries for the given tracks.

        Each dict includes track metadata and all audio feature fields.
        """
        results: list[dict[str, Any]] = []

        for tid in track_ids:
            track = session.get(Track, tid)
            if track is None or not track.is_analyzed or track.audio_features is None:
                continue

            af = track.audio_features
            results.append(
                {
                    "track_id": track.id,
                    "title": track.title,
                    "artist": track.artist.name if track.artist else None,
                    "duration_seconds": track.duration_seconds,
                    "tempo": af.tempo,
                    "key": af.key_name,
                    "loudness_mean": af.loudness_mean,
                    "dynamic_range": af.dynamic_range,
                    "energy": af.energy,
                    "brightness": af.brightness,
                    "warmth": af.warmth,
                    "beat_strength": af.beat_strength,
                    "tempo_stability": af.tempo_stability,
                    "zero_crossing_rate": af.zero_crossing_rate,
                }
            )

        return results

    def compare_artists(
        self, session: Session, artist_ids: list[int]
    ) -> list[dict[str, Any]]:
        """Return side-by-side style profile dicts for the given artists."""
        results: list[dict[str, Any]] = []

        for aid in artist_ids:
            profile = (
                session.query(StyleProfile)
                .filter_by(artist_id=aid, genre_id=None)
                .first()
            )
            if profile is None:
                profile = self.compute_artist_profile(session, aid)
            if profile is None:
                continue

            artist = session.get(Artist, aid)
            results.append(
                {
                    "artist_id": aid,
                    "name": artist.name if artist else "Unknown",
                    "avg_tempo": profile.avg_tempo,
                    "avg_loudness": profile.avg_loudness,
                    "avg_energy": profile.avg_energy,
                    "avg_brightness": profile.avg_brightness,
                    "avg_warmth": profile.avg_warmth,
                    "dominant_key": profile.dominant_key,
                    "dominant_mode": profile.dominant_mode,
                    "track_count": profile.track_count,
                }
            )

        return results

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _aggregate_features(features: list[AudioFeatures]) -> dict[str, Any]:
        """Compute mean values across a list of AudioFeatures records."""
        n = len(features)

        def _safe_mean(attr: str) -> float | None:
            vals = [getattr(f, attr) for f in features if getattr(f, attr) is not None]
            return round(sum(vals) / len(vals), 4) if vals else None

        # Dominant key = most common key
        keys = [f.key for f in features if f.key is not None]
        modes = [f.mode for f in features if f.mode is not None]
        dominant_key = Counter(keys).most_common(1)[0][0] if keys else None
        dominant_mode = Counter(modes).most_common(1)[0][0] if modes else None

        return {
            "avg_tempo": _safe_mean("tempo"),
            "avg_loudness": _safe_mean("loudness_mean"),
            "avg_energy": _safe_mean("energy"),
            "avg_brightness": _safe_mean("brightness"),
            "avg_warmth": _safe_mean("warmth"),
            "dominant_key": dominant_key,
            "dominant_mode": dominant_mode,
            "track_count": n,
        }

    @staticmethod
    def _upsert_profile(
        session: Session,
        *,
        artist_id: int | None,
        genre_id: int | None,
        data: dict[str, Any],
    ) -> StyleProfile:
        """Insert or update a StyleProfile record."""
        existing = (
            session.query(StyleProfile)
            .filter_by(artist_id=artist_id, genre_id=genre_id)
            .first()
        )

        if existing:
            for key, value in data.items():
                if key not in ("artist_id", "genre_id"):
                    setattr(existing, key, value)
            existing.computed_at = datetime.now(timezone.utc)
            return existing

        profile = StyleProfile(**data)
        session.add(profile)
        session.flush()
        return profile
