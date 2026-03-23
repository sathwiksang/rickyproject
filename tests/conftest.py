"""
SonicLens — Pytest Configuration & Fixtures

Provides a clean in-memory database and Flask test client for each
test function, ensuring complete isolation between tests.
"""

from __future__ import annotations

import pytest
from flask import Flask
from flask.testing import FlaskClient

from backend.app import create_app
from backend.database import create_all_tables, drop_all_tables, get_session, init_engine
from backend.models import Artist, Genre, Track


@pytest.fixture(scope="function")
def app() -> Flask:
    """Create a fresh app with an in-memory database for each test."""
    import os
    os.environ["FLASK_ENV"] = "testing"
    application = create_app()
    yield application


@pytest.fixture(scope="function")
def client(app: Flask) -> FlaskClient:
    """Flask test client bound to the test app."""
    return app.test_client()


@pytest.fixture(scope="function")
def seed_basic_data():
    """Insert a minimal artist + track for tests that need existing records."""
    with get_session() as session:
        artist = Artist(name="Test Artist", country="US")
        session.add(artist)
        session.flush()

        genre = Genre(name="Test Genre", description="For testing")
        session.add(genre)
        session.flush()

        track = Track(
            title="Test Track",
            artist_id=artist.id,
            duration_seconds=200.0,
            release_year=2023,
            is_analyzed=False,
        )
        session.add(track)
        session.flush()
        track.genres.append(genre)

    return {"artist_id": artist.id, "genre_id": genre.id, "track_id": track.id}
