"""
SonicLens — Spotify API Service
================================
Spotify Web API client using the Client Credentials flow.
No user login required — works for searching and fetching public track data.

Features fetched from Spotify Audio Features API:
  tempo, energy, key, loudness, mode, danceability → beat_strength,
  valence → warmth, acousticness → (1-x) → brightness
"""

from __future__ import annotations

import os
import time
from typing import Optional

import requests


SPOTIFY_AUTH_URL = "https://accounts.spotify.com/api/token"
SPOTIFY_API_BASE = "https://api.spotify.com/v1"


class SpotifyService:
    """Thread-safe Spotify API client with automatic token refresh."""

    def __init__(self, client_id: str = "", client_secret: str = ""):
        self._client_id = client_id or os.getenv("SPOTIFY_CLIENT_ID", "")
        self._client_secret = client_secret or os.getenv("SPOTIFY_CLIENT_SECRET", "")
        self._token: Optional[str] = None
        self._token_expiry: float = 0.0

    # ------------------------------------------------------------------
    # Auth
    # ------------------------------------------------------------------

    @property
    def configured(self) -> bool:
        return bool(self._client_id and self._client_secret)

    def _get_token(self) -> str:
        if not self.configured:
            raise RuntimeError(
                "Spotify credentials not configured. "
                "Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET in your .env file."
            )
        if self._token and time.time() < self._token_expiry - 60:
            return self._token
        resp = requests.post(
            SPOTIFY_AUTH_URL,
            data={"grant_type": "client_credentials"},
            auth=(self._client_id, self._client_secret),
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        self._token = data["access_token"]
        self._token_expiry = time.time() + data.get("expires_in", 3600)
        return self._token

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._get_token()}"}

    def _get(self, path: str, params: dict | None = None) -> dict:
        url = f"{SPOTIFY_API_BASE}{path}"
        resp = requests.get(url, headers=self._headers(), params=params or {}, timeout=10)
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search_tracks(self, query: str, limit: int = 20) -> list[dict]:
        """Search Spotify for tracks. Returns a list of simplified track dicts."""
        if not query.strip():
            return []
        data = self._get("/search", {"q": query, "type": "track", "limit": min(limit, 50)})
        items = data.get("tracks", {}).get("items", [])
        return [self._simplify_track(t) for t in items if t]

    # ------------------------------------------------------------------
    # Single track + audio features
    # ------------------------------------------------------------------

    def get_track(self, spotify_id: str) -> dict:
        """Get a single Spotify track's metadata."""
        return self._simplify_track(self._get(f"/tracks/{spotify_id}"))

    def get_audio_features(self, spotify_id: str) -> dict | None:
        """Get Spotify audio features for a single track."""
        try:
            return self._get(f"/audio-features/{spotify_id}")
        except requests.HTTPError:
            return None

    def get_artist(self, artist_id: str) -> dict:
        """Get artist metadata including genres."""
        return self._get(f"/artists/{artist_id}")

    # ------------------------------------------------------------------
    # Import into SonicLens DB
    # ------------------------------------------------------------------

    def import_track(self, session, spotify_id: str) -> dict:
        """
        Fetch a Spotify track + audio features, then persist to DB.

        Returns the serialized track dict (same format as _track_to_dict).
        Skips Librosa — uses Spotify's ML-computed audio features directly.
        """
        from backend.models import (
            Album, Artist, AudioFeatures, Genre, Track, SpectralFeatures
        )

        # 1. Fetch from Spotify
        sp_track = self._get(f"/tracks/{spotify_id}")
        sp_features = self.get_audio_features(spotify_id)

        # 2. Artist
        sp_artist = sp_track["artists"][0] if sp_track.get("artists") else {}
        artist_name = sp_artist.get("name", "Unknown Artist")
        artist = session.query(Artist).filter_by(name=artist_name).first()
        if artist is None:
            # Try to get country from full artist object
            country = None
            try:
                full_artist = self.get_artist(sp_artist["id"])
                genres = full_artist.get("genres", [])
                country = None  # Spotify doesn't provide country for artists
            except Exception:
                genres = []
            artist = Artist(
                name=artist_name,
                spotify_id=sp_artist.get("id"),
            )
            session.add(artist)
            session.flush()

        # 3. Album
        sp_album = sp_track.get("album", {})
        album_title = sp_album.get("name")
        album = None
        if album_title:
            album = session.query(Album).filter_by(
                title=album_title, artist_id=artist.id
            ).first()
            if album is None:
                release_date = sp_album.get("release_date", "")
                release_year = int(release_date[:4]) if release_date and len(release_date) >= 4 else None
                album = Album(
                    title=album_title,
                    artist_id=artist.id,
                    release_year=release_year,
                    cover_url=(sp_album.get("images") or [{}])[0].get("url"),
                    spotify_id=sp_album.get("id"),
                )
                session.add(album)
                session.flush()

        # 4. Release year
        release_date = sp_track.get("album", {}).get("release_date", "")
        release_year = int(release_date[:4]) if release_date and len(release_date) >= 4 else None

        # 5. Check for existing track (by spotify_id or title+artist)
        existing = None
        if sp_track.get("id"):
            existing = session.query(Track).filter_by(spotify_id=sp_track["id"]).first()
        if existing is None:
            existing = session.query(Track).filter_by(
                title=sp_track.get("name", ""), artist_id=artist.id
            ).first()

        if existing:
            track = existing
        else:
            track = Track(
                title=sp_track.get("name", "Unknown"),
                artist_id=artist.id,
                album_id=album.id if album else None,
                release_year=release_year,
                duration_seconds=(sp_track.get("duration_ms") or 0) / 1000,
                spotify_id=sp_track.get("id"),
                is_analyzed=False,
            )
            session.add(track)
            session.flush()

        # 6. Attach genres (from Spotify's track-level genres or artist genres)
        try:
            artist_full = self.get_artist(sp_artist["id"])
            sp_genres = artist_full.get("genres", [])[:5]  # top 5 genres
        except Exception:
            sp_genres = []

        for gname in sp_genres:
            gname = gname.title()
            genre = session.query(Genre).filter_by(name=gname).first()
            if genre is None:
                genre = Genre(name=gname)
                session.add(genre)
                session.flush()
            if genre not in track.genres:
                track.genres.append(genre)

        # 7. Audio features from Spotify (mark as analyzed)
        if sp_features:
            af = session.query(AudioFeatures).filter_by(track_id=track.id).first()
            if af is None:
                af = AudioFeatures(track_id=track.id)
                session.add(af)

            # Map Spotify features → SonicLens schema
            af.tempo          = sp_features.get("tempo")
            af.beat_strength  = sp_features.get("danceability")   # 0-1
            af.tempo_stability = sp_features.get("danceability")   # proxy
            af.key            = sp_features.get("key")             # 0-11
            af.mode           = sp_features.get("mode")            # 0/1
            af.key_confidence = None                               # not in Spotify
            af.loudness_mean  = sp_features.get("loudness")        # dB negative
            af.loudness_std   = None
            af.dynamic_range  = None
            af.energy         = sp_features.get("energy")          # 0-1
            # brightness ← inverse of acousticness (more acoustic = less bright)
            acousticness = sp_features.get("acousticness")
            af.brightness     = round(1.0 - acousticness, 6) if acousticness is not None else None
            af.warmth         = sp_features.get("valence")         # 0-1 positivity
            af.zero_crossing_rate = None                           # not in Spotify

            track.is_analyzed = True
            session.flush()

        session.flush()

        # Return a simple dict matching what the frontend expects
        return self._track_db_to_dict(track)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _simplify_track(t: dict) -> dict:
        """Convert Spotify track object → lightweight dict for the UI."""
        if not t:
            return {}
        album = t.get("album", {})
        images = album.get("images") or t.get("images") or []
        release_date = album.get("release_date", "")
        return {
            "spotify_id": t.get("id"),
            "title": t.get("name"),
            "artist_name": ", ".join(a["name"] for a in t.get("artists", [])),
            "artist_spotify_id": t["artists"][0]["id"] if t.get("artists") else None,
            "album_title": album.get("name"),
            "release_year": int(release_date[:4]) if release_date and len(release_date) >= 4 else None,
            "duration_seconds": round((t.get("duration_ms") or 0) / 1000, 1),
            "album_art": images[0]["url"] if images else None,
            "preview_url": t.get("preview_url"),
            "external_url": t.get("external_urls", {}).get("spotify"),
            "popularity": t.get("popularity"),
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
