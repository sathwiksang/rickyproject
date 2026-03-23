-- =========================================================================
-- SonicLens — Database Schema (Microsoft Access / ANSI SQL Compatible)
-- =========================================================================
-- This schema can be executed in Microsoft Access SQL view or any
-- ANSI-compliant RDBMS. ORM models in backend/models.py mirror this
-- schema exactly.
-- =========================================================================

-- Artists
CREATE TABLE artists (
    id            AUTOINCREMENT PRIMARY KEY,
    name          VARCHAR(255)  NOT NULL UNIQUE,
    country       VARCHAR(100),
    bio           MEMO,
    image_url     VARCHAR(500),
    spotify_id    VARCHAR(50)   UNIQUE,
    musicbrainz_id VARCHAR(36)  UNIQUE,
    created_at    DATETIME      DEFAULT Now(),
    updated_at    DATETIME      DEFAULT Now()
);

-- Genres (hierarchical via parent_id)
CREATE TABLE genres (
    id            AUTOINCREMENT PRIMARY KEY,
    name          VARCHAR(100)  NOT NULL UNIQUE,
    parent_id     INTEGER       REFERENCES genres(id),
    description   MEMO
);

-- Albums
CREATE TABLE albums (
    id            AUTOINCREMENT PRIMARY KEY,
    title         VARCHAR(255)  NOT NULL,
    artist_id     INTEGER       NOT NULL REFERENCES artists(id) ON DELETE CASCADE,
    release_year  INTEGER,
    cover_url     VARCHAR(500),
    spotify_id    VARCHAR(50)   UNIQUE,
    created_at    DATETIME      DEFAULT Now(),
    CONSTRAINT uq_album_artist UNIQUE (title, artist_id),
    CONSTRAINT ck_album_year   CHECK (release_year IS NULL OR (release_year >= 1900 AND release_year <= 2100))
);

-- Tracks
CREATE TABLE tracks (
    id                AUTOINCREMENT PRIMARY KEY,
    title             VARCHAR(255)  NOT NULL,
    artist_id         INTEGER       NOT NULL REFERENCES artists(id) ON DELETE CASCADE,
    album_id          INTEGER       REFERENCES albums(id) ON DELETE SET NULL,
    duration_seconds  DOUBLE,
    file_path         VARCHAR(500),
    release_year      INTEGER,
    spotify_id        VARCHAR(50)   UNIQUE,
    is_analyzed       YESNO         DEFAULT FALSE,
    created_at        DATETIME      DEFAULT Now(),
    updated_at        DATETIME      DEFAULT Now(),
    CONSTRAINT ck_duration CHECK (duration_seconds IS NULL OR duration_seconds > 0)
);

CREATE INDEX ix_tracks_artist ON tracks (artist_id);
CREATE INDEX ix_tracks_album  ON tracks (album_id);

-- Track ↔ Genre junction (many-to-many)
CREATE TABLE track_genres (
    track_id  INTEGER NOT NULL REFERENCES tracks(id) ON DELETE CASCADE,
    genre_id  INTEGER NOT NULL REFERENCES genres(id) ON DELETE CASCADE,
    CONSTRAINT pk_track_genres PRIMARY KEY (track_id, genre_id)
);

-- Audio Features (one-to-one with tracks)
CREATE TABLE audio_features (
    id                AUTOINCREMENT PRIMARY KEY,
    track_id          INTEGER       NOT NULL UNIQUE REFERENCES tracks(id) ON DELETE CASCADE,
    tempo             DOUBLE,
    beat_strength     DOUBLE,
    tempo_stability   DOUBLE,
    [key]             INTEGER,
    mode              INTEGER,
    key_confidence    DOUBLE,
    loudness_mean     DOUBLE,
    loudness_std      DOUBLE,
    dynamic_range     DOUBLE,
    brightness        DOUBLE,
    warmth            DOUBLE,
    energy            DOUBLE,
    zero_crossing_rate DOUBLE,
    analyzed_at       DATETIME      DEFAULT Now(),
    CONSTRAINT ck_key  CHECK ([key] IS NULL OR ([key] >= 0 AND [key] <= 11)),
    CONSTRAINT ck_mode CHECK (mode IS NULL OR mode IN (0, 1))
);

-- Spectral Features (one-to-one with tracks)
CREATE TABLE spectral_features (
    id                       AUTOINCREMENT PRIMARY KEY,
    track_id                 INTEGER  NOT NULL UNIQUE REFERENCES tracks(id) ON DELETE CASCADE,
    spectral_centroid_mean   DOUBLE,
    spectral_centroid_std    DOUBLE,
    spectral_bandwidth_mean  DOUBLE,
    spectral_bandwidth_std   DOUBLE,
    spectral_rolloff_mean    DOUBLE,
    spectral_rolloff_std     DOUBLE,
    spectral_contrast_mean   DOUBLE,
    spectral_flatness_mean   DOUBLE,
    mfcc_means               MEMO,
    mfcc_stds                MEMO,
    chroma_mean              MEMO,
    analyzed_at              DATETIME DEFAULT Now()
);

-- Style Profiles (aggregated per artist or genre)
CREATE TABLE style_profiles (
    id              AUTOINCREMENT PRIMARY KEY,
    artist_id       INTEGER       REFERENCES artists(id) ON DELETE CASCADE,
    genre_id        INTEGER       REFERENCES genres(id) ON DELETE CASCADE,
    avg_tempo       DOUBLE,
    avg_loudness    DOUBLE,
    avg_energy      DOUBLE,
    avg_brightness  DOUBLE,
    avg_warmth      DOUBLE,
    dominant_key    INTEGER,
    dominant_mode   INTEGER,
    track_count     INTEGER       DEFAULT 0,
    computed_at     DATETIME      DEFAULT Now(),
    CONSTRAINT ck_profile_scope CHECK (
        (artist_id IS NOT NULL AND genre_id IS NULL) OR
        (artist_id IS NULL AND genre_id IS NOT NULL)
    )
);

-- Analysis Runs (audit log)
CREATE TABLE analysis_runs (
    id            AUTOINCREMENT PRIMARY KEY,
    track_id      INTEGER       NOT NULL REFERENCES tracks(id) ON DELETE CASCADE,
    status        VARCHAR(20)   DEFAULT 'pending',
    error_message MEMO,
    duration_ms   INTEGER,
    started_at    DATETIME      DEFAULT Now(),
    completed_at  DATETIME,
    CONSTRAINT ck_status CHECK (status IN ('pending', 'running', 'success', 'failed'))
);


-- =========================================================================
-- Parameterized Queries (Access Query Builder compatible)
-- =========================================================================

-- Q1: Tracks by artist with features
-- SELECT t.title, t.duration_seconds, af.tempo, af.[key], af.loudness_mean, af.energy
-- FROM tracks t
-- INNER JOIN audio_features af ON t.id = af.track_id
-- WHERE t.artist_id = [Enter Artist ID]
-- ORDER BY t.title;

-- Q2: Genre average features (for Power BI)
-- SELECT g.name AS genre_name,
--        AVG(af.tempo) AS avg_tempo,
--        AVG(af.loudness_mean) AS avg_loudness,
--        AVG(af.energy) AS avg_energy,
--        COUNT(t.id) AS track_count
-- FROM genres g
-- INNER JOIN track_genres tg ON g.id = tg.genre_id
-- INNER JOIN tracks t ON t.id = tg.track_id
-- INNER JOIN audio_features af ON af.track_id = t.id
-- GROUP BY g.name;

-- Q3: Compare two tracks
-- SELECT t.title, af.tempo, af.[key], af.mode, af.loudness_mean,
--        af.energy, af.brightness, af.warmth
-- FROM tracks t
-- INNER JOIN audio_features af ON t.id = af.track_id
-- WHERE t.id IN ([Track ID 1], [Track ID 2]);

-- Q4: Loudest tracks
-- SELECT TOP 10 t.title, a.name AS artist, af.loudness_mean, af.energy
-- FROM tracks t
-- INNER JOIN artists a ON t.artist_id = a.id
-- INNER JOIN audio_features af ON t.id = af.track_id
-- ORDER BY af.loudness_mean DESC;

-- Q5: Tempo distribution by decade
-- SELECT INT(t.release_year / 10) * 10 AS decade,
--        AVG(af.tempo) AS avg_tempo,
--        COUNT(t.id) AS track_count
-- FROM tracks t
-- INNER JOIN audio_features af ON t.id = af.track_id
-- WHERE t.release_year IS NOT NULL
-- GROUP BY INT(t.release_year / 10) * 10
-- ORDER BY decade;
