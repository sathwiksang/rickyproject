"""
SonicLens — Metadata Enrichment Service

Fetches supplementary metadata from external music APIs
(Spotify, MusicBrainz) and merges it into the local database.

This service is optional — the core application functions without
external API credentials configured.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

import requests
from sqlalchemy.orm import Session

from backend.models import Artist, Track

logger = logging.getLogger(__name__)

# MusicBrainz base URL (no auth required, just a user-agent)
_MUSICBRAINZ_API = "https://musicbrainz.org/ws/2"
_MUSICBRAINZ_HEADERS = {
    "Accept": "application/json",
    "User-Agent": "SonicLens/1.0.0 (academic-project)",
}

# Spotify auth endpoint
_SPOTIFY_TOKEN_URL = "https://accounts.spotify.com/api/token"
_SPOTIFY_API = "https://api.spotify.com/v1"


class EnrichmentService:
    """
    Fetches and applies external metadata to local artist and track
    records. Designed to be fault-tolerant — enrichment failures are
    logged but never propagated to callers.
    """

    def __init__(
        self,
        spotify_client_id: str = "",
        spotify_client_secret: str = "",
    ) -> None:
        self._spotify_id = spotify_client_id
        self._spotify_secret = spotify_client_secret
        self._spotify_token: Optional[str] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def enrich_artist(self, session: Session, artist_id: int) -> dict[str, Any]:
        """
        Attempt to enrich an artist record from MusicBrainz and Spotify.

        Returns a dict summarizing which fields were updated.
        """
        artist = session.get(Artist, artist_id)
        if artist is None:
            raise ValueError(f"Artist with id={artist_id} not found.")

        updates: dict[str, Any] = {}

        mb_data = self._fetch_musicbrainz_artist(artist.name)
        if mb_data:
            if not artist.musicbrainz_id and mb_data.get("id"):
                artist.musicbrainz_id = mb_data["id"]
                updates["musicbrainz_id"] = mb_data["id"]
            if not artist.country and mb_data.get("country"):
                artist.country = mb_data["country"]
                updates["country"] = mb_data["country"]

        if self._spotify_id and self._spotify_secret:
            sp_data = self._fetch_spotify_artist(artist.name)
            if sp_data:
                if not artist.spotify_id and sp_data.get("id"):
                    artist.spotify_id = sp_data["id"]
                    updates["spotify_id"] = sp_data["id"]
                if not artist.image_url and sp_data.get("images"):
                    artist.image_url = sp_data["images"][0].get("url")
                    updates["image_url"] = artist.image_url

        logger.info("Enriched artist %d with fields: %s", artist_id, list(updates.keys()))
        return updates

    # ------------------------------------------------------------------
    # MusicBrainz
    # ------------------------------------------------------------------

    def _fetch_musicbrainz_artist(self, name: str) -> Optional[dict[str, Any]]:
        """Search MusicBrainz for an artist by name."""
        try:
            resp = requests.get(
                f"{_MUSICBRAINZ_API}/artist",
                params={"query": name, "limit": 1, "fmt": "json"},
                headers=_MUSICBRAINZ_HEADERS,
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            artists = data.get("artists", [])
            return artists[0] if artists else None
        except requests.RequestException as exc:
            logger.warning("MusicBrainz lookup failed for %r: %s", name, exc)
            return None

    # ------------------------------------------------------------------
    # Spotify
    # ------------------------------------------------------------------

    def _get_spotify_token(self) -> Optional[str]:
        """Obtain a Spotify client credentials token."""
        if self._spotify_token:
            return self._spotify_token
        try:
            resp = requests.post(
                _SPOTIFY_TOKEN_URL,
                data={"grant_type": "client_credentials"},
                auth=(self._spotify_id, self._spotify_secret),
                timeout=10,
            )
            resp.raise_for_status()
            self._spotify_token = resp.json().get("access_token")
            return self._spotify_token
        except requests.RequestException as exc:
            logger.warning("Spotify token acquisition failed: %s", exc)
            return None

    def _fetch_spotify_artist(self, name: str) -> Optional[dict[str, Any]]:
        """Search Spotify for an artist by name."""
        token = self._get_spotify_token()
        if not token:
            return None
        try:
            resp = requests.get(
                f"{_SPOTIFY_API}/search",
                params={"q": name, "type": "artist", "limit": 1},
                headers={"Authorization": f"Bearer {token}"},
                timeout=10,
            )
            resp.raise_for_status()
            items = resp.json().get("artists", {}).get("items", [])
            return items[0] if items else None
        except requests.RequestException as exc:
            logger.warning("Spotify lookup failed for %r: %s", name, exc)
            return None
