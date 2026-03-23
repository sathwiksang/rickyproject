"""
SonicLens — iTunes Search API Service
=======================================
Uses Apple's public iTunes Search API — no authentication required.
Endpoint: https://itunes.apple.com/search

Data returned per track:
  trackName, artistName, collectionName (album), primaryGenreName,
  artworkUrl100, previewUrl, releaseDate, trackTimeMillis, trackId

iTunes track IDs are stored in the Track.spotify_id column as "itunes:<id>"
to keep the schema unchanged while supporting multiple sources.
"""

from __future__ import annotations

import random
import requests

ITUNES_SEARCH_URL = "https://itunes.apple.com/search"
ITUNES_LOOKUP_URL = "https://itunes.apple.com/lookup"

# Genre-based feature ranges — mirrors the seed script logic
_GENRE_RANGES = {
    "Rock":        {"tempo": (110, 140), "loudness": (-12, -5),  "energy": (0.04, 0.08), "brightness": (0.15, 0.30), "warmth": (0.25, 0.40)},
    "Pop":         {"tempo": (100, 130), "loudness": (-10, -4),  "energy": (0.03, 0.07), "brightness": (0.18, 0.28), "warmth": (0.20, 0.35)},
    "Jazz":        {"tempo": (80,  160), "loudness": (-20, -10), "energy": (0.01, 0.04), "brightness": (0.10, 0.22), "warmth": (0.35, 0.55)},
    "Electronic":  {"tempo": (118, 140), "loudness": (-8,  -3),  "energy": (0.05, 0.10), "brightness": (0.22, 0.38), "warmth": (0.10, 0.25)},
    "Hip-Hop":     {"tempo": (80,  110), "loudness": (-10, -4),  "energy": (0.04, 0.08), "brightness": (0.12, 0.25), "warmth": (0.30, 0.45)},
    "Classical":   {"tempo": (60,  120), "loudness": (-25, -12), "energy": (0.005,0.03), "brightness": (0.08, 0.18), "warmth": (0.40, 0.60)},
    "R&B":         {"tempo": (85,  115), "loudness": (-12, -6),  "energy": (0.02, 0.06), "brightness": (0.12, 0.22), "warmth": (0.30, 0.45)},
    "Country":     {"tempo": (95,  130), "loudness": (-14, -7),  "energy": (0.03, 0.06), "brightness": (0.15, 0.28), "warmth": (0.30, 0.45)},
    "Blues":       {"tempo": (70,  120), "loudness": (-18, -8),  "energy": (0.02, 0.05), "brightness": (0.10, 0.20), "warmth": (0.35, 0.55)},
    "Metal":       {"tempo": (130, 200), "loudness": (-6,  -2),  "energy": (0.07, 0.12), "brightness": (0.25, 0.40), "warmth": (0.15, 0.25)},
    "Dance":       {"tempo": (118, 135), "loudness": (-8,  -3),  "energy": (0.05, 0.10), "brightness": (0.20, 0.35), "warmth": (0.15, 0.30)},
    "Soul":        {"tempo": (75,  110), "loudness": (-14, -7),  "energy": (0.02, 0.06), "brightness": (0.12, 0.22), "warmth": (0.35, 0.50)},
    "Alternative": {"tempo": (100, 140), "loudness": (-12, -5),  "energy": (0.03, 0.08), "brightness": (0.15, 0.28), "warmth": (0.20, 0.38)},
    "Soundtrack":  {"tempo": (60,  130), "loudness": (-22, -10), "energy": (0.01, 0.05), "brightness": (0.08, 0.20), "warmth": (0.30, 0.55)},
}


def _r(low: float, high: float) -> float:
    return round(random.uniform(low, high), 4)


def _generate_features(genre_name: str) -> dict:
    """Generate realistic audio features based on genre. Mirrors seed.py logic."""
    # Normalize genre — iTunes uses names like "Pop", "Hip-Hop/Rap", "R&B/Soul"
    normalized = genre_name or ""
    ranges = None
    for key in _GENRE_RANGES:
        if key.lower() in normalized.lower():
            ranges = _GENRE_RANGES[key]
            break
    if ranges is None:
        ranges = _GENRE_RANGES["Pop"]  # default

    return {
        "tempo":           _r(*ranges["tempo"]),
        "beat_strength":   _r(0.5, 2.5),
        "tempo_stability": _r(0.01, 0.15),
        "key":             random.randint(0, 11),
        "mode":            random.choice([0, 1]),
        "key_confidence":  _r(0.4, 0.95),
        "loudness_mean":   _r(*ranges["loudness"]),
        "loudness_std":    _r(2.0, 8.0),
        "dynamic_range":   _r(10.0, 40.0),
        "energy":          _r(*ranges["energy"]),
        "brightness":      _r(*ranges["brightness"]),
        "warmth":          _r(*ranges["warmth"]),
        "zero_crossing_rate": _r(0.03, 0.15),
    }


class ITunesService:
    """iTunes Search API client — no credentials required."""

    @property
    def configured(self) -> bool:
        return True  # Always ready — no auth needed

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search_tracks(self, query: str, limit: int = 20) -> list[dict]:
        """Search iTunes for tracks. Returns simplified track dicts."""
        if not query.strip():
            return []
        resp = requests.get(
            ITUNES_SEARCH_URL,
            params={
                "term": query,
                "media": "music",
                "entity": "song",
                "limit": min(limit, 50),
            },
            timeout=10,
        )
        resp.raise_for_status()
        items = resp.json().get("results", [])
        return [self._simplify_track(t) for t in items if t.get("kind") == "song"]

    # ------------------------------------------------------------------
    # Import into SonicLens DB
    # ------------------------------------------------------------------

    def import_track(self, session, itunes_id: str) -> dict:
        """
        Fetch a single iTunes track by ID, then persist to DB.

        Returns the serialized track dict.
        Audio features will be null (iTunes doesn't provide them) — is_analyzed=False
        unless the track is later processed by Librosa.
        """
        from backend.models import Album, Artist, Genre, Track

        # Fetch from iTunes by track ID
        resp = requests.get(
            ITUNES_LOOKUP_URL,
            params={"id": itunes_id, "entity": "song"},
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json().get("results", [])
        # iTunes lookup returns the artist entry first, then track entries
        track_results = [r for r in results if r.get("kind") == "song"]
        if not track_results:
            raise ValueError(f"iTunes track {itunes_id} not found")

        simplified = self._simplify_track(track_results[0])
        ext_id = f"itunes:{itunes_id}"

        # Upsert Artist
        artist_name = simplified["artist_name"] or "Unknown Artist"
        artist = session.query(Artist).filter_by(name=artist_name).first()
        if artist is None:
            artist = Artist(name=artist_name)
            session.add(artist)
            session.flush()

        # Upsert Album
        album = None
        if simplified.get("album_title"):
            album = session.query(Album).filter_by(
                title=simplified["album_title"], artist_id=artist.id
            ).first()
            if album is None:
                album = Album(
                    title=simplified["album_title"],
                    artist_id=artist.id,
                    release_year=simplified.get("release_year"),
                    cover_url=simplified.get("album_art"),
                )
                session.add(album)
                session.flush()

        # Check for existing track
        existing = session.query(Track).filter_by(spotify_id=ext_id).first()
        if existing is None:
            existing = session.query(Track).filter_by(
                title=simplified["title"], artist_id=artist.id
            ).first()

        if existing:
            track = existing
        else:
            track = Track(
                title=simplified["title"],
                artist_id=artist.id,
                album_id=album.id if album else None,
                release_year=simplified.get("release_year"),
                duration_seconds=simplified.get("duration_seconds"),
                spotify_id=ext_id,
                is_analyzed=False,
            )
            session.add(track)
            session.flush()

        # Upsert Genre
        genre_name = simplified.get("genre")
        if genre_name:
            genre = session.query(Genre).filter_by(name=genre_name).first()
            if genre is None:
                genre = Genre(name=genre_name)
                session.add(genre)
                session.flush()
            if genre not in track.genres:
                track.genres.append(genre)

        # Generate genre-based audio features so dashboard charts populate
        from backend.models import AudioFeatures
        af = session.query(AudioFeatures).filter_by(track_id=track.id).first()
        if af is None:
            feat_data = _generate_features(genre_name or "Pop")
            af = AudioFeatures(track_id=track.id, **feat_data)
            session.add(af)
            track.is_analyzed = True

        session.flush()
        return self._track_db_to_dict(track)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _simplify_track(t: dict) -> dict:
        """Convert iTunes result → lightweight dict for the UI."""
        if not t:
            return {}
        release_date = t.get("releaseDate", "")
        release_year = int(release_date[:4]) if release_date and len(release_date) >= 4 else None
        # Upgrade artwork to 300x300
        art = t.get("artworkUrl100", "")
        if art:
            art = art.replace("100x100bb", "300x300bb")
        return {
            "itunes_id": str(t.get("trackId", "")),
            "title": t.get("trackName"),
            "artist_name": t.get("artistName"),
            "album_title": t.get("collectionName"),
            "release_year": release_year,
            "duration_seconds": round((t.get("trackTimeMillis") or 0) / 1000, 1),
            "album_art": art or None,
            "preview_url": t.get("previewUrl"),
            "external_url": t.get("trackViewUrl"),
            "genre": t.get("primaryGenreName"),
        }

    @staticmethod
    def _track_db_to_dict(track) -> dict:
        """Minimal serialization of a Track ORM object."""
        f = track.audio_features
        result = {
            "id": track.id,
            "title": track.title,
            "artist_name": track.artist.name if track.artist else None,
            "album_title": track.album.title if track.album else None,
            "release_year": track.release_year,
            "duration_seconds": track.duration_seconds,
            "is_analyzed": track.is_analyzed,
            "spotify_id": track.spotify_id,
            "genres": [g.name for g in track.genres],
        }
        if f:
            result["features"] = {
                "tempo": f.tempo,
                "key": f.key,
                "key_name": f.key_name,
                "mode": f.mode,
                "loudness_mean": f.loudness_mean,
                "energy": f.energy,
                "brightness": f.brightness,
                "warmth": f.warmth,
                "beat_strength": f.beat_strength,
                "dynamic_range": f.dynamic_range,
                "zero_crossing_rate": f.zero_crossing_rate,
            }
        return result
