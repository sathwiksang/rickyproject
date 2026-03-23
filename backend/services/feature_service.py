"""
SonicLens — Feature Extraction Service

Orchestrates the full pipeline: audio file → Librosa extraction →
ORM persistence → analysis audit logging.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from backend.audio_processor import AudioProcessor, FullFeatureSet
from backend.models import (
    AnalysisRun,
    AudioFeatures,
    SpectralFeatures,
    Track,
)

logger = logging.getLogger(__name__)


class FeatureService:
    """
    High-level service that bridges the audio processing engine
    with the relational data layer.
    """

    def __init__(self, processor: AudioProcessor | None = None) -> None:
        self._processor = processor or AudioProcessor()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze_track(self, session: Session, track_id: int) -> FullFeatureSet:
        """
        Extract features from a track's audio file and persist them.

        Parameters
        ----------
        session : Session
            Active SQLAlchemy session (caller manages transaction).
        track_id : int
            Primary key of the Track to analyze.

        Returns
        -------
        FullFeatureSet
            The complete extraction result.

        Raises
        ------
        ValueError
            If the track doesn't exist or has no audio file path.
        FileNotFoundError
            If the audio file is missing on disk.
        """
        track = session.get(Track, track_id)
        if track is None:
            raise ValueError(f"Track with id={track_id} not found.")
        if not track.file_path:
            raise ValueError(f"Track {track_id} has no associated audio file.")

        audio_path = Path(track.file_path)

        # Create audit log entry
        run = AnalysisRun(track_id=track_id, status="running")
        session.add(run)
        session.flush()

        start = time.monotonic()
        try:
            features = self._processor.extract_all(audio_path)
        except Exception as exc:
            run.status = "failed"
            run.error_message = str(exc)
            run.completed_at = datetime.now(timezone.utc)
            run.duration_ms = int((time.monotonic() - start) * 1000)
            raise
        else:
            run.status = "success"
            run.completed_at = datetime.now(timezone.utc)
            run.duration_ms = int((time.monotonic() - start) * 1000)

        self._persist_features(session, track, features)

        track.is_analyzed = True
        track.duration_seconds = features.duration_seconds

        logger.info(
            "Track %d analyzed in %d ms", track_id, run.duration_ms
        )
        return features

    def reanalyze_track(self, session: Session, track_id: int) -> FullFeatureSet:
        """
        Delete existing features and re-run extraction.

        Useful when the processing pipeline is updated.
        """
        track = session.get(Track, track_id)
        if track is None:
            raise ValueError(f"Track with id={track_id} not found.")

        # Remove existing features
        if track.audio_features:
            session.delete(track.audio_features)
        if track.spectral_features:
            session.delete(track.spectral_features)
        session.flush()

        return self.analyze_track(session, track_id)

    # ------------------------------------------------------------------
    # Persistence Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _persist_features(
        session: Session,
        track: Track,
        features: FullFeatureSet,
    ) -> None:
        """Map extraction dataclasses to ORM records and attach to session."""
        audio = AudioFeatures(
            track_id=track.id,
            tempo=features.rhythm.tempo,
            beat_strength=features.rhythm.beat_strength,
            tempo_stability=features.rhythm.tempo_stability,
            key=features.tonal.key,
            mode=features.tonal.mode,
            key_confidence=features.tonal.key_confidence,
            loudness_mean=features.loudness.loudness_mean,
            loudness_std=features.loudness.loudness_std,
            dynamic_range=features.loudness.dynamic_range,
            energy=features.loudness.energy,
            brightness=features.timbre.brightness,
            warmth=features.timbre.warmth,
            zero_crossing_rate=features.spectral.zero_crossing_rate,
        )

        spectral = SpectralFeatures(
            track_id=track.id,
            spectral_centroid_mean=features.spectral.centroid_mean,
            spectral_centroid_std=features.spectral.centroid_std,
            spectral_bandwidth_mean=features.spectral.bandwidth_mean,
            spectral_bandwidth_std=features.spectral.bandwidth_std,
            spectral_rolloff_mean=features.spectral.rolloff_mean,
            spectral_rolloff_std=features.spectral.rolloff_std,
            spectral_contrast_mean=features.spectral.contrast_mean,
            spectral_flatness_mean=features.spectral.flatness_mean,
            mfcc_means=",".join(str(v) for v in features.spectral.mfcc_means),
            mfcc_stds=",".join(str(v) for v in features.spectral.mfcc_stds),
            chroma_mean=",".join(str(v) for v in features.tonal.chroma_mean),
        )

        # Upsert: replace if exists
        if track.audio_features:
            session.delete(track.audio_features)
        if track.spectral_features:
            session.delete(track.spectral_features)
        session.flush()

        session.add(audio)
        session.add(spectral)
