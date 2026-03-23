"""
SonicLens — Database Models

Fully normalized relational schema for musical feature analysis.
Each model maps to a single responsibility and enforces referential
integrity through foreign keys and constraints.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)


class Base(DeclarativeBase):
    """Declarative base with shared column conventions."""

    pass


# ---------------------------------------------------------------------------
# Junction table: track ↔ genre (many-to-many)
# ---------------------------------------------------------------------------
from sqlalchemy import Table, Column

track_genres = Table(
    "track_genres",
    Base.metadata,
    Column("track_id", Integer, ForeignKey("tracks.id", ondelete="CASCADE"), primary_key=True),
    Column("genre_id", Integer, ForeignKey("genres.id", ondelete="CASCADE"), primary_key=True),
)


# ---------------------------------------------------------------------------
# Core Entities
# ---------------------------------------------------------------------------
class Artist(Base):
    """Represents a musical artist or band."""

    __tablename__ = "artists"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    country: Mapped[Optional[str]] = mapped_column(String(100))
    bio: Mapped[Optional[str]] = mapped_column(Text)
    image_url: Mapped[Optional[str]] = mapped_column(String(500))
    spotify_id: Mapped[Optional[str]] = mapped_column(String(50), unique=True)
    musicbrainz_id: Mapped[Optional[str]] = mapped_column(String(36), unique=True)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    albums: Mapped[list[Album]] = relationship(back_populates="artist", cascade="all, delete-orphan")
    tracks: Mapped[list[Track]] = relationship(back_populates="artist", cascade="all, delete-orphan")
    style_profiles: Mapped[list[StyleProfile]] = relationship(
        back_populates="artist",
        cascade="all, delete-orphan",
        foreign_keys="StyleProfile.artist_id",
    )

    def __repr__(self) -> str:
        return f"<Artist id={self.id} name={self.name!r}>"


class Genre(Base):
    """Genre taxonomy with optional parent for hierarchical classification."""

    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    parent_id: Mapped[Optional[int]] = mapped_column(ForeignKey("genres.id"))
    description: Mapped[Optional[str]] = mapped_column(Text)

    # Self-referential relationship
    parent: Mapped[Optional[Genre]] = relationship(remote_side=[id])
    tracks: Mapped[list[Track]] = relationship(
        secondary=track_genres, back_populates="genres"
    )

    def __repr__(self) -> str:
        return f"<Genre id={self.id} name={self.name!r}>"


class Album(Base):
    """Album-level grouping for tracks."""

    __tablename__ = "albums"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    artist_id: Mapped[int] = mapped_column(
        ForeignKey("artists.id", ondelete="CASCADE"), nullable=False
    )
    release_year: Mapped[Optional[int]] = mapped_column(Integer)
    cover_url: Mapped[Optional[str]] = mapped_column(String(500))
    spotify_id: Mapped[Optional[str]] = mapped_column(String(50), unique=True)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        UniqueConstraint("title", "artist_id", name="uq_album_artist"),
        CheckConstraint("release_year IS NULL OR release_year BETWEEN 1900 AND 2100"),
    )

    # Relationships
    artist: Mapped[Artist] = relationship(back_populates="albums")
    tracks: Mapped[list[Track]] = relationship(back_populates="album", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Album id={self.id} title={self.title!r}>"


class Track(Base):
    """Core track entity — the central node of the schema."""

    __tablename__ = "tracks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    artist_id: Mapped[int] = mapped_column(
        ForeignKey("artists.id", ondelete="CASCADE"), nullable=False
    )
    album_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("albums.id", ondelete="SET NULL")
    )
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float)
    file_path: Mapped[Optional[str]] = mapped_column(String(500))
    release_year: Mapped[Optional[int]] = mapped_column(Integer)
    spotify_id: Mapped[Optional[str]] = mapped_column(String(50), unique=True)
    is_analyzed: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        Index("ix_tracks_artist", "artist_id"),
        Index("ix_tracks_album", "album_id"),
        CheckConstraint("duration_seconds IS NULL OR duration_seconds > 0"),
    )

    # Relationships
    artist: Mapped[Artist] = relationship(back_populates="tracks")
    album: Mapped[Optional[Album]] = relationship(back_populates="tracks")
    genres: Mapped[list[Genre]] = relationship(
        secondary=track_genres, back_populates="tracks"
    )
    audio_features: Mapped[Optional[AudioFeatures]] = relationship(
        back_populates="track", uselist=False, cascade="all, delete-orphan"
    )
    spectral_features: Mapped[Optional[SpectralFeatures]] = relationship(
        back_populates="track", uselist=False, cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Track id={self.id} title={self.title!r}>"


# ---------------------------------------------------------------------------
# Feature Tables
# ---------------------------------------------------------------------------
class AudioFeatures(Base):
    """
    Extracted audio features for a single track.

    One-to-one with Track. Features are populated by the audio
    processing engine (Librosa) after analysis.
    """

    __tablename__ = "audio_features"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    track_id: Mapped[int] = mapped_column(
        ForeignKey("tracks.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    # Rhythmic features
    tempo: Mapped[Optional[float]] = mapped_column(Float, comment="BPM")
    beat_strength: Mapped[Optional[float]] = mapped_column(Float, comment="Average onset strength")
    tempo_stability: Mapped[Optional[float]] = mapped_column(
        Float, comment="Std deviation of inter-beat intervals"
    )

    # Tonal features
    key: Mapped[Optional[int]] = mapped_column(
        Integer, comment="Pitch class (0=C, 1=C#, ..., 11=B)"
    )
    mode: Mapped[Optional[int]] = mapped_column(
        Integer, comment="0=minor, 1=major"
    )
    key_confidence: Mapped[Optional[float]] = mapped_column(Float)

    # Loudness / dynamics
    loudness_mean: Mapped[Optional[float]] = mapped_column(Float, comment="Mean RMS energy in dB")
    loudness_std: Mapped[Optional[float]] = mapped_column(Float, comment="Dynamic range indicator")
    dynamic_range: Mapped[Optional[float]] = mapped_column(Float, comment="Peak-to-trough dB")

    # Timbral summary
    brightness: Mapped[Optional[float]] = mapped_column(Float, comment="Spectral centroid mean")
    warmth: Mapped[Optional[float]] = mapped_column(Float, comment="Low-frequency energy ratio")

    # Energy / structure
    energy: Mapped[Optional[float]] = mapped_column(Float, comment="Overall RMS energy")
    zero_crossing_rate: Mapped[Optional[float]] = mapped_column(Float)

    analyzed_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        CheckConstraint("key IS NULL OR (key >= 0 AND key <= 11)"),
        CheckConstraint("mode IS NULL OR mode IN (0, 1)"),
    )

    # Relationships
    track: Mapped[Track] = relationship(back_populates="audio_features")

    # Human-readable key names
    KEY_NAMES: dict[int, str] = {
        0: "C", 1: "C#", 2: "D", 3: "D#", 4: "E", 5: "F",
        6: "F#", 7: "G", 8: "G#", 9: "A", 10: "A#", 11: "B",
    }

    @property
    def key_name(self) -> str | None:
        if self.key is None:
            return None
        note = self.KEY_NAMES.get(self.key, "?")
        mode_label = "major" if self.mode == 1 else "minor"
        return f"{note} {mode_label}"


class SpectralFeatures(Base):
    """
    Detailed spectral analysis data per track.

    Stores aggregated spectral descriptors and MFCC coefficients
    as comma-separated values for compact storage.
    """

    __tablename__ = "spectral_features"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    track_id: Mapped[int] = mapped_column(
        ForeignKey("tracks.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    spectral_centroid_mean: Mapped[Optional[float]] = mapped_column(Float)
    spectral_centroid_std: Mapped[Optional[float]] = mapped_column(Float)
    spectral_bandwidth_mean: Mapped[Optional[float]] = mapped_column(Float)
    spectral_bandwidth_std: Mapped[Optional[float]] = mapped_column(Float)
    spectral_rolloff_mean: Mapped[Optional[float]] = mapped_column(Float)
    spectral_rolloff_std: Mapped[Optional[float]] = mapped_column(Float)
    spectral_contrast_mean: Mapped[Optional[float]] = mapped_column(Float)
    spectral_flatness_mean: Mapped[Optional[float]] = mapped_column(Float)

    # MFCC coefficients stored as CSV strings for flexibility
    mfcc_means: Mapped[Optional[str]] = mapped_column(
        Text, comment="Comma-separated mean MFCC coefficients"
    )
    mfcc_stds: Mapped[Optional[str]] = mapped_column(
        Text, comment="Comma-separated std MFCC coefficients"
    )

    chroma_mean: Mapped[Optional[str]] = mapped_column(
        Text, comment="Comma-separated mean chroma vector (12 bins)"
    )

    analyzed_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    track: Mapped[Track] = relationship(back_populates="spectral_features")

    def get_mfcc_means_list(self) -> list[float]:
        """Parse stored MFCC means into a float list."""
        if not self.mfcc_means:
            return []
        return [float(v.strip()) for v in self.mfcc_means.split(",") if v.strip()]

    def get_chroma_vector(self) -> list[float]:
        """Parse stored chroma vector into a float list."""
        if not self.chroma_mean:
            return []
        return [float(v.strip()) for v in self.chroma_mean.split(",") if v.strip()]


# ---------------------------------------------------------------------------
# Aggregation / Profiling
# ---------------------------------------------------------------------------
class StyleProfile(Base):
    """
    Aggregated style vector for an artist or genre.

    Computed by averaging audio features across all analyzed tracks
    belonging to the target entity. Supports both artist-level and
    genre-level profiling via nullable foreign keys.
    """

    __tablename__ = "style_profiles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    artist_id: Mapped[Optional[int]] = mapped_column(ForeignKey("artists.id", ondelete="CASCADE"))
    genre_id: Mapped[Optional[int]] = mapped_column(ForeignKey("genres.id", ondelete="CASCADE"))

    avg_tempo: Mapped[Optional[float]] = mapped_column(Float)
    avg_loudness: Mapped[Optional[float]] = mapped_column(Float)
    avg_energy: Mapped[Optional[float]] = mapped_column(Float)
    avg_brightness: Mapped[Optional[float]] = mapped_column(Float)
    avg_warmth: Mapped[Optional[float]] = mapped_column(Float)
    dominant_key: Mapped[Optional[int]] = mapped_column(Integer)
    dominant_mode: Mapped[Optional[int]] = mapped_column(Integer)
    track_count: Mapped[int] = mapped_column(Integer, default=0)

    computed_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        CheckConstraint(
            "(artist_id IS NOT NULL AND genre_id IS NULL) OR "
            "(artist_id IS NULL AND genre_id IS NOT NULL)",
            name="ck_profile_scope",
        ),
    )

    # Relationships
    artist: Mapped[Optional[Artist]] = relationship(
        back_populates="style_profiles", foreign_keys=[artist_id]
    )

    @property
    def scope_label(self) -> str:
        if self.artist_id:
            return f"artist:{self.artist_id}"
        return f"genre:{self.genre_id}"


class AnalysisRun(Base):
    """Audit log entry for each feature extraction execution."""

    __tablename__ = "analysis_runs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    track_id: Mapped[int] = mapped_column(
        ForeignKey("tracks.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), default="pending", comment="pending | running | success | failed"
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer)
    started_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column()

    __table_args__ = (
        CheckConstraint("status IN ('pending', 'running', 'success', 'failed')"),
    )
