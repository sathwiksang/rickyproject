"""
SonicLens — Audio Feature Extraction Engine

Processes audio files through Librosa to extract a comprehensive set of
musical features: rhythmic, tonal, loudness, timbral, and spectral.

Usage:
    processor = AudioProcessor(sample_rate=22050, hop_length=512)
    result = processor.extract_all(Path("track.mp3"))
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import librosa
import numpy as np
from numpy.typing import NDArray

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RhythmFeatures:
    """Rhythmic descriptors extracted from onset and beat analysis."""

    tempo: float
    beat_strength: float
    tempo_stability: float


@dataclass(frozen=True)
class TonalFeatures:
    """Tonal descriptors from chroma and key estimation."""

    key: int  # 0–11 pitch class
    mode: int  # 0=minor, 1=major
    key_confidence: float
    chroma_mean: list[float] = field(default_factory=list)


@dataclass(frozen=True)
class LoudnessFeatures:
    """Loudness and dynamic range descriptors."""

    loudness_mean: float
    loudness_std: float
    dynamic_range: float
    energy: float


@dataclass(frozen=True)
class SpectralDescriptors:
    """Spectral shape descriptors and MFCC coefficients."""

    centroid_mean: float
    centroid_std: float
    bandwidth_mean: float
    bandwidth_std: float
    rolloff_mean: float
    rolloff_std: float
    contrast_mean: float
    flatness_mean: float
    zero_crossing_rate: float
    mfcc_means: list[float] = field(default_factory=list)
    mfcc_stds: list[float] = field(default_factory=list)


@dataclass(frozen=True)
class TimbralSummary:
    """High-level timbral characteristics."""

    brightness: float  # spectral centroid (normalized)
    warmth: float  # low-frequency energy ratio


@dataclass(frozen=True)
class FullFeatureSet:
    """Complete feature extraction result for a single audio track."""

    file_path: str
    duration_seconds: float
    rhythm: RhythmFeatures
    tonal: TonalFeatures
    loudness: LoudnessFeatures
    spectral: SpectralDescriptors
    timbre: TimbralSummary


class AudioProcessor:
    """
    Stateless feature extraction pipeline.

    Loads an audio file once, then runs each feature extraction stage
    against the shared waveform and spectrogram representations.
    """

    KEY_LABELS: list[str] = [
        "C", "C#", "D", "D#", "E", "F",
        "F#", "G", "G#", "A", "A#", "B",
    ]

    def __init__(
        self,
        sample_rate: int = 22_050,
        hop_length: int = 512,
        n_fft: int = 2048,
        n_mfcc: int = 13,
    ) -> None:
        self.sr = sample_rate
        self.hop_length = hop_length
        self.n_fft = n_fft
        self.n_mfcc = n_mfcc

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def extract_all(self, audio_path: Path) -> FullFeatureSet:
        """
        Run the full extraction pipeline on an audio file.

        Parameters
        ----------
        audio_path : Path
            Path to the audio file (wav, mp3, flac, ogg, etc.).

        Returns
        -------
        FullFeatureSet
            Dataclass containing every extracted feature group.

        Raises
        ------
        FileNotFoundError
            If the audio file does not exist.
        librosa.util.exceptions.ParameterError
            If the file cannot be decoded.
        """
        audio_path = Path(audio_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        logger.info("Loading audio: %s", audio_path.name)
        y, sr = librosa.load(str(audio_path), sr=self.sr, mono=True)
        duration = librosa.get_duration(y=y, sr=sr)

        logger.info("Extracting features for %.1fs of audio…", duration)

        # Pre-compute shared representations
        stft = np.abs(librosa.stft(y, n_fft=self.n_fft, hop_length=self.hop_length))
        mel_spec = librosa.feature.melspectrogram(
            y=y, sr=sr, n_fft=self.n_fft, hop_length=self.hop_length
        )

        rhythm = self._extract_rhythm(y, sr)
        tonal = self._extract_tonal(y, sr)
        loudness = self._extract_loudness(y, sr, stft)
        spectral = self._extract_spectral(y, sr, stft)
        timbre = self._compute_timbral_summary(y, sr, spectral)

        logger.info("Feature extraction complete for %s", audio_path.name)

        return FullFeatureSet(
            file_path=str(audio_path),
            duration_seconds=round(duration, 3),
            rhythm=rhythm,
            tonal=tonal,
            loudness=loudness,
            spectral=spectral,
            timbre=timbre,
        )

    # ------------------------------------------------------------------
    # Rhythm
    # ------------------------------------------------------------------

    def _extract_rhythm(self, y: NDArray, sr: int) -> RhythmFeatures:
        """Extract tempo, beat strength, and tempo stability."""
        onset_env = librosa.onset.onset_strength(
            y=y, sr=sr, hop_length=self.hop_length
        )
        tempo_array = librosa.feature.tempo(
            onset_envelope=onset_env, sr=sr, hop_length=self.hop_length
        )
        tempo = float(tempo_array[0]) if tempo_array.size > 0 else 0.0

        # Beat tracking for stability analysis
        _, beat_frames = librosa.beat.beat_track(
            onset_envelope=onset_env, sr=sr, hop_length=self.hop_length
        )

        beat_strength = float(np.mean(onset_env))

        # Tempo stability: lower std of inter-beat intervals → more stable
        if len(beat_frames) > 1:
            beat_times = librosa.frames_to_time(
                beat_frames, sr=sr, hop_length=self.hop_length
            )
            ibi = np.diff(beat_times)
            tempo_stability = float(np.std(ibi))
        else:
            tempo_stability = 0.0

        return RhythmFeatures(
            tempo=round(tempo, 2),
            beat_strength=round(beat_strength, 6),
            tempo_stability=round(tempo_stability, 6),
        )

    # ------------------------------------------------------------------
    # Tonal
    # ------------------------------------------------------------------

    def _extract_tonal(self, y: NDArray, sr: int) -> TonalFeatures:
        """Estimate musical key and mode from chroma features."""
        chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=self.hop_length)
        chroma_mean = np.mean(chroma, axis=1)

        # Key estimation via chroma correlation with major/minor profiles
        key, mode, confidence = self._estimate_key(chroma_mean)

        return TonalFeatures(
            key=key,
            mode=mode,
            key_confidence=round(confidence, 4),
            chroma_mean=[round(float(v), 6) for v in chroma_mean],
        )

    @staticmethod
    def _estimate_key(chroma_mean: NDArray) -> tuple[int, int, float]:
        """
        Estimate key using Krumhansl-Kessler key profiles.

        Returns (pitch_class, mode, confidence) where mode is 1 for major,
        0 for minor, and confidence is the max Pearson correlation.
        """
        major_profile = np.array(
            [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
        )
        minor_profile = np.array(
            [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
        )

        best_corr = -1.0
        best_key = 0
        best_mode = 1

        for shift in range(12):
            shifted = np.roll(chroma_mean, shift)

            corr_major = float(np.corrcoef(shifted, major_profile)[0, 1])
            if corr_major > best_corr:
                best_corr = corr_major
                best_key = shift
                best_mode = 1

            corr_minor = float(np.corrcoef(shifted, minor_profile)[0, 1])
            if corr_minor > best_corr:
                best_corr = corr_minor
                best_key = shift
                best_mode = 0

        return best_key, best_mode, max(best_corr, 0.0)

    # ------------------------------------------------------------------
    # Loudness
    # ------------------------------------------------------------------

    def _extract_loudness(
        self, y: NDArray, sr: int, stft: NDArray
    ) -> LoudnessFeatures:
        """Extract loudness descriptors from RMS energy."""
        rms = librosa.feature.rms(
            y=y, frame_length=self.n_fft, hop_length=self.hop_length
        )[0]

        # Convert to dB scale, clipping silence
        rms_db = librosa.amplitude_to_db(rms, ref=np.max)

        energy = float(np.mean(rms))
        loudness_mean = float(np.mean(rms_db))
        loudness_std = float(np.std(rms_db))
        dynamic_range = float(np.max(rms_db) - np.min(rms_db))

        return LoudnessFeatures(
            loudness_mean=round(loudness_mean, 4),
            loudness_std=round(loudness_std, 4),
            dynamic_range=round(dynamic_range, 4),
            energy=round(energy, 8),
        )

    # ------------------------------------------------------------------
    # Spectral
    # ------------------------------------------------------------------

    def _extract_spectral(
        self, y: NDArray, sr: int, stft: NDArray
    ) -> SpectralDescriptors:
        """Extract spectral shape descriptors and MFCC coefficients."""
        centroid = librosa.feature.spectral_centroid(
            y=y, sr=sr, n_fft=self.n_fft, hop_length=self.hop_length
        )[0]
        bandwidth = librosa.feature.spectral_bandwidth(
            y=y, sr=sr, n_fft=self.n_fft, hop_length=self.hop_length
        )[0]
        rolloff = librosa.feature.spectral_rolloff(
            y=y, sr=sr, n_fft=self.n_fft, hop_length=self.hop_length
        )[0]
        contrast = librosa.feature.spectral_contrast(
            S=stft, sr=sr, hop_length=self.hop_length
        )
        flatness = librosa.feature.spectral_flatness(
            y=y, n_fft=self.n_fft, hop_length=self.hop_length
        )[0]
        zcr = librosa.feature.zero_crossing_rate(
            y=y, frame_length=self.n_fft, hop_length=self.hop_length
        )[0]

        mfccs = librosa.feature.mfcc(
            y=y, sr=sr, n_mfcc=self.n_mfcc, n_fft=self.n_fft,
            hop_length=self.hop_length,
        )

        return SpectralDescriptors(
            centroid_mean=round(float(np.mean(centroid)), 4),
            centroid_std=round(float(np.std(centroid)), 4),
            bandwidth_mean=round(float(np.mean(bandwidth)), 4),
            bandwidth_std=round(float(np.std(bandwidth)), 4),
            rolloff_mean=round(float(np.mean(rolloff)), 4),
            rolloff_std=round(float(np.std(rolloff)), 4),
            contrast_mean=round(float(np.mean(contrast)), 4),
            flatness_mean=round(float(np.mean(flatness)), 8),
            zero_crossing_rate=round(float(np.mean(zcr)), 6),
            mfcc_means=[round(float(v), 4) for v in np.mean(mfccs, axis=1)],
            mfcc_stds=[round(float(v), 4) for v in np.std(mfccs, axis=1)],
        )

    # ------------------------------------------------------------------
    # Timbral Summary
    # ------------------------------------------------------------------

    def _compute_timbral_summary(
        self,
        y: NDArray,
        sr: int,
        spectral: SpectralDescriptors,
    ) -> TimbralSummary:
        """
        Derive high-level timbral characteristics.

        brightness = normalized spectral centroid (0–1 scale)
        warmth     = ratio of energy below 500 Hz to total energy
        """
        # Brightness: centroid relative to Nyquist
        nyquist = sr / 2.0
        brightness = spectral.centroid_mean / nyquist if nyquist > 0 else 0.0

        # Warmth: proportion of energy in low frequencies
        stft_full = np.abs(librosa.stft(y, n_fft=self.n_fft, hop_length=self.hop_length))
        freqs = librosa.fft_frequencies(sr=sr, n_fft=self.n_fft)
        low_mask = freqs <= 500.0
        total_energy = float(np.sum(stft_full**2))
        low_energy = float(np.sum(stft_full[low_mask] ** 2))
        warmth = low_energy / total_energy if total_energy > 0 else 0.0

        return TimbralSummary(
            brightness=round(brightness, 6),
            warmth=round(warmth, 6),
        )
