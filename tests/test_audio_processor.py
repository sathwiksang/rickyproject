"""
SonicLens — Audio Processor Unit Tests

Tests the feature extraction engine against synthetic audio signals
to verify correct computation of rhythm, tonal, loudness, spectral,
and timbral features.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import pytest

try:
    import librosa
    import soundfile as sf
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

if LIBROSA_AVAILABLE:
    from backend.audio_processor import AudioProcessor, FullFeatureSet


@pytest.fixture
def processor() -> "AudioProcessor":
    """AudioProcessor with default settings."""
    return AudioProcessor(sample_rate=22050, hop_length=512)


@pytest.fixture
def sine_wave_file() -> Path:
    """Generate a temporary WAV file containing a 440 Hz sine wave."""
    sr = 22050
    duration = 3.0
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    y = 0.5 * np.sin(2 * np.pi * 440 * t)

    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    sf.write(tmp.name, y, sr)
    return Path(tmp.name)


@pytest.fixture
def drum_pattern_file() -> Path:
    """Generate a rhythmic click track at ~120 BPM."""
    sr = 22050
    duration = 5.0
    y = np.zeros(int(sr * duration))

    # Place clicks at 120 BPM intervals (0.5s apart)
    for beat_time in np.arange(0, duration, 0.5):
        idx = int(beat_time * sr)
        click_len = min(int(0.01 * sr), len(y) - idx)
        y[idx : idx + click_len] = 0.8

    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    sf.write(tmp.name, y, sr)
    return Path(tmp.name)


@pytest.mark.skipif(not LIBROSA_AVAILABLE, reason="librosa not installed")
class TestAudioProcessor:
    """Feature extraction correctness tests."""

    def test_extract_all_returns_full_feature_set(self, processor, sine_wave_file):
        result = processor.extract_all(sine_wave_file)
        assert isinstance(result, FullFeatureSet)
        assert result.duration_seconds > 0

    def test_rhythm_features_populated(self, processor, sine_wave_file):
        result = processor.extract_all(sine_wave_file)
        assert result.rhythm.tempo > 0
        assert result.rhythm.beat_strength >= 0

    def test_tonal_features_key_range(self, processor, sine_wave_file):
        result = processor.extract_all(sine_wave_file)
        assert 0 <= result.tonal.key <= 11
        assert result.tonal.mode in (0, 1)
        assert 0.0 <= result.tonal.key_confidence <= 1.0
        assert len(result.tonal.chroma_mean) == 12

    def test_loudness_features(self, processor, sine_wave_file):
        result = processor.extract_all(sine_wave_file)
        assert result.loudness.energy > 0
        assert result.loudness.dynamic_range >= 0

    def test_spectral_features(self, processor, sine_wave_file):
        result = processor.extract_all(sine_wave_file)
        assert result.spectral.centroid_mean > 0
        assert result.spectral.bandwidth_mean > 0
        assert len(result.spectral.mfcc_means) == 13

    def test_timbral_summary(self, processor, sine_wave_file):
        result = processor.extract_all(sine_wave_file)
        assert 0.0 <= result.timbre.brightness <= 1.0
        assert 0.0 <= result.timbre.warmth <= 1.0

    def test_file_not_found_raises(self, processor):
        with pytest.raises(FileNotFoundError):
            processor.extract_all(Path("/nonexistent/track.wav"))

    def test_drum_pattern_tempo_near_120(self, processor, drum_pattern_file):
        """A click track at 120 BPM should yield a tempo estimate near 120."""
        result = processor.extract_all(drum_pattern_file)
        # Allow generous tolerance — synthetic clicks aren't perfect
        assert 80 <= result.rhythm.tempo <= 180
