"""
SonicLens — Database Seed Script

Populates the database with realistic sample data for demonstration
and development purposes. Includes artists, albums, tracks, genres,
simulated audio features, and pre-computed style profiles.

Usage:
    python -m backend.seed
"""

from __future__ import annotations

import random
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import get_config
from backend.database import create_all_tables, get_session, init_engine
from backend.models import (
    Album,
    Artist,
    AudioFeatures,
    Genre,
    SpectralFeatures,
    StyleProfile,
    Track,
)

random.seed(42)

# ---------------------------------------------------------------------------
# Sample data definitions
# ---------------------------------------------------------------------------

GENRES = [
    ("Rock", None, "Guitar-driven popular music"),
    ("Pop", None, "Mainstream popular music"),
    ("Jazz", None, "Improvisational music rooted in blues and swing"),
    ("Electronic", None, "Synthesizer and sequencer-based music"),
    ("Hip-Hop", None, "Rhythmic vocal music over beats"),
    ("Classical", None, "Western art music tradition"),
    ("R&B", None, "Rhythm and blues"),
    ("Country", None, "American roots music"),
    ("Blues", None, "African American musical tradition"),
    ("Metal", None, "Heavy, amplified rock subgenre"),
    ("Indie Rock", "Rock", "Independent / alternative rock"),
    ("Synthwave", "Electronic", "Retro 80s-inspired electronic"),
    ("Neo-Soul", "R&B", "Modern soul music"),
    ("Bebop", "Jazz", "Fast-paced improvisational jazz"),
]

ARTISTS_AND_ALBUMS = [
    {
        "name": "Aurora Waves",
        "country": "NO",
        "albums": [
            {"title": "Northern Lights", "year": 2021, "tracks": [
                "Glacial Drift", "Midnight Sun", "Fjord Whispers", "Boreal Dawn",
            ]},
            {"title": "Echo Chamber", "year": 2023, "tracks": [
                "Reverb City", "Pulse Decay", "Signal Lost",
            ]},
        ],
        "genres": ["Electronic", "Synthwave"],
    },
    {
        "name": "The Velvet Roots",
        "country": "US",
        "albums": [
            {"title": "Analog Heart", "year": 2019, "tracks": [
                "Tape Hiss Love", "Copper Wire Blues", "Transistor Radio",
            ]},
            {"title": "Rust & Gold", "year": 2022, "tracks": [
                "Iron Lullaby", "Patina", "Golden Hour", "Oxidized Dream",
            ]},
        ],
        "genres": ["Rock", "Indie Rock", "Blues"],
    },
    {
        "name": "Mika Thornton",
        "country": "GB",
        "albums": [
            {"title": "Glass Ceiling", "year": 2020, "tracks": [
                "Shatter Point", "Transparent", "Refraction", "Prism",
            ]},
        ],
        "genres": ["Pop", "R&B", "Neo-Soul"],
    },
    {
        "name": "Cecil Monroe Trio",
        "country": "US",
        "albums": [
            {"title": "Blue Smoke Sessions", "year": 2018, "tracks": [
                "Velvet Stride", "Harlem After Dark", "Chromatic Waltz",
                "Bourbon Street Serenade", "Midnight at Birdland",
            ]},
        ],
        "genres": ["Jazz", "Bebop"],
    },
    {
        "name": "Binary Sunset",
        "country": "DE",
        "albums": [
            {"title": "Machine Dreams", "year": 2023, "tracks": [
                "Neural Cascade", "Silicon Valley Requiem", "Quantum Loop",
                "Digital Rain",
            ]},
            {"title": "Voltage", "year": 2024, "tracks": [
                "Capacitor", "Ohm Mantra", "Current State", "Watt If",
            ]},
        ],
        "genres": ["Electronic", "Synthwave"],
    },
    {
        "name": "Rosewood",
        "country": "US",
        "albums": [
            {"title": "Heartland", "year": 2021, "tracks": [
                "Dusty Road", "Porch Light", "Steel Guitar Sunday",
                "County Line",
            ]},
        ],
        "genres": ["Country", "Rock"],
    },
]

# Feature generation ranges per genre profile
GENRE_FEATURE_RANGES = {
    "Rock":       {"tempo": (110, 140), "loudness": (-12, -5),  "energy": (0.04, 0.08), "brightness": (0.15, 0.30), "warmth": (0.25, 0.40)},
    "Pop":        {"tempo": (100, 130), "loudness": (-10, -4),  "energy": (0.03, 0.07), "brightness": (0.18, 0.28), "warmth": (0.20, 0.35)},
    "Jazz":       {"tempo": (80, 160),  "loudness": (-20, -10), "energy": (0.01, 0.04), "brightness": (0.10, 0.22), "warmth": (0.35, 0.55)},
    "Electronic": {"tempo": (118, 140), "loudness": (-8, -3),   "energy": (0.05, 0.10), "brightness": (0.22, 0.38), "warmth": (0.10, 0.25)},
    "Hip-Hop":    {"tempo": (80, 110),  "loudness": (-10, -4),  "energy": (0.04, 0.08), "brightness": (0.12, 0.25), "warmth": (0.30, 0.45)},
    "Classical":  {"tempo": (60, 120),  "loudness": (-25, -12), "energy": (0.005, 0.03),"brightness": (0.08, 0.18), "warmth": (0.40, 0.60)},
    "R&B":        {"tempo": (85, 115),  "loudness": (-12, -6),  "energy": (0.02, 0.06), "brightness": (0.12, 0.22), "warmth": (0.30, 0.45)},
    "Country":    {"tempo": (95, 130),  "loudness": (-14, -7),  "energy": (0.03, 0.06), "brightness": (0.15, 0.28), "warmth": (0.30, 0.45)},
    "Blues":       {"tempo": (70, 120),  "loudness": (-18, -8),  "energy": (0.02, 0.05), "brightness": (0.10, 0.20), "warmth": (0.35, 0.55)},
    "Metal":      {"tempo": (130, 200), "loudness": (-6, -2),   "energy": (0.07, 0.12), "brightness": (0.25, 0.40), "warmth": (0.15, 0.25)},
}


def _rand(low: float, high: float) -> float:
    return round(random.uniform(low, high), 4)


def _generate_features(genre_name: str) -> dict:
    """Generate plausible audio features based on genre ranges."""
    # Default to Rock if genre not profiled
    ranges = GENRE_FEATURE_RANGES.get(genre_name, GENRE_FEATURE_RANGES["Rock"])
    return {
        "tempo": _rand(*ranges["tempo"]),
        "beat_strength": _rand(0.5, 2.5),
        "tempo_stability": _rand(0.01, 0.15),
        "key": random.randint(0, 11),
        "mode": random.choice([0, 1]),
        "key_confidence": _rand(0.4, 0.95),
        "loudness_mean": _rand(*ranges["loudness"]),
        "loudness_std": _rand(2.0, 8.0),
        "dynamic_range": _rand(10.0, 40.0),
        "energy": _rand(*ranges["energy"]),
        "brightness": _rand(*ranges["brightness"]),
        "warmth": _rand(*ranges["warmth"]),
        "zero_crossing_rate": _rand(0.03, 0.15),
    }


def _generate_spectral() -> dict:
    """Generate plausible spectral features."""
    return {
        "spectral_centroid_mean": _rand(800, 4000),
        "spectral_centroid_std": _rand(200, 1200),
        "spectral_bandwidth_mean": _rand(1500, 3500),
        "spectral_bandwidth_std": _rand(300, 900),
        "spectral_rolloff_mean": _rand(3000, 8000),
        "spectral_rolloff_std": _rand(500, 2000),
        "spectral_contrast_mean": _rand(15, 30),
        "spectral_flatness_mean": _rand(0.001, 0.1),
        "mfcc_means": ",".join(str(_rand(-200, 200)) for _ in range(13)),
        "mfcc_stds": ",".join(str(_rand(10, 80)) for _ in range(13)),
        "chroma_mean": ",".join(str(_rand(0.2, 0.8)) for _ in range(12)),
    }


# ---------------------------------------------------------------------------
# Seed execution
# ---------------------------------------------------------------------------

def seed_database() -> None:
    """Populate the database with sample records."""
    with get_session() as session:
        # Genres
        genre_map: dict[str, Genre] = {}
        for name, parent_name, desc in GENRES:
            parent_id = genre_map[parent_name].id if parent_name else None
            genre = Genre(name=name, parent_id=parent_id, description=desc)
            session.add(genre)
            session.flush()
            genre_map[name] = genre

        # Artists, albums, tracks
        for artist_def in ARTISTS_AND_ALBUMS:
            artist = Artist(name=artist_def["name"], country=artist_def["country"])
            session.add(artist)
            session.flush()

            primary_genre = artist_def["genres"][0]

            for album_def in artist_def["albums"]:
                album = Album(
                    title=album_def["title"],
                    artist_id=artist.id,
                    release_year=album_def["year"],
                )
                session.add(album)
                session.flush()

                for track_title in album_def["tracks"]:
                    track = Track(
                        title=track_title,
                        artist_id=artist.id,
                        album_id=album.id,
                        release_year=album_def["year"],
                        duration_seconds=_rand(150, 360),
                        is_analyzed=True,
                    )
                    session.add(track)
                    session.flush()

                    # Attach genres
                    for gname in artist_def["genres"]:
                        if gname in genre_map:
                            track.genres.append(genre_map[gname])

                    # Generate and attach features
                    feat_data = _generate_features(primary_genre)
                    af = AudioFeatures(track_id=track.id, **feat_data)
                    session.add(af)

                    sf_data = _generate_spectral()
                    sf = SpectralFeatures(track_id=track.id, **sf_data)
                    session.add(sf)

        session.flush()
        print(f"[OK] Seeded {session.query(Track).count()} tracks across "
              f"{session.query(Artist).count()} artists and "
              f"{session.query(Genre).count()} genres.")


if __name__ == "__main__":
    cfg = get_config()
    init_engine(cfg.SQLALCHEMY_DATABASE_URI)
    create_all_tables()
    seed_database()
