"""
SonicLens — Feature Service Tests

Integration tests verifying the orchestration between the audio
processing engine and the database persistence layer.
"""

from __future__ import annotations

from backend.database import get_session
from backend.models import Artist, Track
from backend.services.feature_service import FeatureService

import pytest


class TestFeatureService:
    """Tests for FeatureService business logic."""

    def test_analyze_nonexistent_track_raises(self, app):
        svc = FeatureService()
        with get_session() as session:
            with pytest.raises(ValueError, match="not found"):
                svc.analyze_track(session, 99999)

    def test_analyze_track_without_file_raises(self, app):
        svc = FeatureService()
        with get_session() as session:
            artist = Artist(name="No File Artist")
            session.add(artist)
            session.flush()

            track = Track(title="No File Track", artist_id=artist.id)
            session.add(track)
            session.flush()

            with pytest.raises(ValueError, match="no associated audio"):
                svc.analyze_track(session, track.id)
