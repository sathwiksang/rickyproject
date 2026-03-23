"""
SonicLens — Application Configuration

Environment-driven configuration with sensible defaults for development,
testing, and production deployments.
"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class _BaseConfig:
    """Shared configuration across all environments."""

    APP_NAME: str = "SonicLens"
    APP_VERSION: str = "1.0.0"

    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-change-in-production")

    # Database
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False

    # Audio Processing
    AUDIO_UPLOAD_DIR: Path = BASE_DIR / "uploads" / "audio"
    ALLOWED_AUDIO_EXTENSIONS: frozenset[str] = frozenset(
        {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"}
    )
    MAX_AUDIO_FILE_SIZE_MB: int = 50

    # Feature Extraction
    SAMPLE_RATE: int = 22_050
    HOP_LENGTH: int = 512
    N_MFCC: int = 13
    N_FFT: int = 2048

    # API
    API_PREFIX: str = "/api/v1"
    ITEMS_PER_PAGE: int = 25
    MAX_COMPARISON_TRACKS: int = 10

    # External APIs
    SPOTIFY_CLIENT_ID: str = os.getenv("SPOTIFY_CLIENT_ID", "")
    SPOTIFY_CLIENT_SECRET: str = os.getenv("SPOTIFY_CLIENT_SECRET", "")
    MUSICBRAINZ_USER_AGENT: str = f"{APP_NAME}/{APP_VERSION}"


class DevelopmentConfig(_BaseConfig):
    """Local development settings."""

    DEBUG: bool = True
    SQLALCHEMY_DATABASE_URI: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{BASE_DIR / 'database' / 'soniclens_dev.db'}",
    )


class TestingConfig(_BaseConfig):
    """Isolated test environment."""

    TESTING: bool = True
    SQLALCHEMY_DATABASE_URI: str = "sqlite:///:memory:"


class ProductionConfig(_BaseConfig):
    """Production deployment — requires real secret key and database URL."""

    DEBUG: bool = False
    SECRET_KEY: str = os.getenv("SECRET_KEY", "prod-secret-must-be-set")
    SQLALCHEMY_DATABASE_URI: str = os.getenv("DATABASE_URL", "sqlite:///soniclens.db")


CONFIG_MAP: dict[str, type[_BaseConfig]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config() -> _BaseConfig:
    """Return the configuration object matching FLASK_ENV."""
    env = os.getenv("FLASK_ENV", "development")
    config_class = CONFIG_MAP.get(env, DevelopmentConfig)
    return config_class()
