"""
SonicLens — Microsoft Access Database Builder
==============================================
Creates SonicLens.accdb with:
  - All 9 normalized tables (full relational schema)
  - Table relationships with referential integrity
  - 7 parameterized saved queries
  - Access Forms: Main Navigation, Track Library, Track Upload,
                  Feature Analysis, Artist Comparison, Dashboard
  - VBA modules: mod_Analytics, mod_DataValidation, mod_WorkflowManager
  - Imports all data from the SQLite development database

Usage (from project root, venv activated):
    python -m backend.create_access_db
"""

from __future__ import annotations
import os
import sqlite3
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_DIR = PROJECT_ROOT / "database"
ACCDB_PATH = str(DB_DIR / "SonicLens.accdb")
SQLITE_PATH = str(DB_DIR / "soniclens_dev.db")


# ---------------------------------------------------------------------------
# 1. Create Access database via COM automation
# ---------------------------------------------------------------------------

def create_accdb():
    try:
        import win32com.client
    except ImportError:
        print("[ERROR] pywin32 not installed. Run: pip install pywin32")
        sys.exit(1)

    if os.path.exists(ACCDB_PATH):
        os.remove(ACCDB_PATH)
        print(f"[INFO] Removed existing: {ACCDB_PATH}")

    print("[INFO] Starting Microsoft Access...")
    access = win32com.client.Dispatch("Access.Application")
    access.Visible = False
    print(f"[INFO] Creating database: {ACCDB_PATH}")
    access.NewCurrentDatabase(ACCDB_PATH)
    time.sleep(2)
    return access


# ---------------------------------------------------------------------------
# 2. Create tables using DAO object model (more reliable than DDL in Access)
# ---------------------------------------------------------------------------

# DAO type constants
DB_TEXT = 10
DB_LONG = 4
DB_DOUBLE = 7
DB_BOOLEAN = 1
DB_DATE = 8
DB_MEMO = 12
DB_INTEGER = 3

# dbRelationDeleteCascade | dbRelationUpdateCascade
REL_CASCADE = 4352


def _add_field(tdef, name, ftype, size=None, required=False, default=None):
    fld = tdef.CreateField(name, ftype)
    if size is not None:
        fld.Size = size
    if required:
        fld.Required = True
    if default is not None:
        fld.DefaultValue = default
    tdef.Fields.Append(fld)
    return fld


def _add_pk_index(tdef, field_name):
    idx = tdef.CreateIndex("PrimaryKey")
    idx.Primary = True
    idx.Unique = True
    idx.Required = True
    fld = idx.CreateField(field_name)
    idx.Fields.Append(fld)
    tdef.Indexes.Append(idx)


def create_tables(access):
    db = access.CurrentDb()
    print("[INFO] Creating tables via DAO...")

    # ---- genres ----
    t = db.CreateTableDef("genres")
    _add_field(t, "id", DB_LONG)
    _add_field(t, "name", DB_TEXT, 100, required=True)
    _add_field(t, "parent_id", DB_LONG)
    _add_field(t, "description", DB_MEMO)
    _add_pk_index(t, "id")
    db.TableDefs.Append(t)
    print("  -> genres")

    # ---- artists ----
    t = db.CreateTableDef("artists")
    _add_field(t, "id", DB_LONG)
    _add_field(t, "name", DB_TEXT, 255, required=True)
    _add_field(t, "country", DB_TEXT, 100)
    _add_field(t, "bio", DB_MEMO)
    _add_field(t, "image_url", DB_MEMO)
    _add_field(t, "spotify_id", DB_TEXT, 50)
    _add_field(t, "musicbrainz_id", DB_TEXT, 36)
    _add_field(t, "created_at", DB_DATE, default="Now()")
    _add_field(t, "updated_at", DB_DATE, default="Now()")
    _add_pk_index(t, "id")
    db.TableDefs.Append(t)
    print("  -> artists")

    # ---- albums ----
    t = db.CreateTableDef("albums")
    _add_field(t, "id", DB_LONG)
    _add_field(t, "title", DB_TEXT, 255, required=True)
    _add_field(t, "artist_id", DB_LONG, required=True)
    _add_field(t, "release_year", DB_INTEGER)
    _add_field(t, "cover_url", DB_MEMO)
    _add_field(t, "spotify_id", DB_TEXT, 50)
    _add_field(t, "created_at", DB_DATE, default="Now()")
    _add_pk_index(t, "id")
    db.TableDefs.Append(t)
    print("  -> albums")

    # ---- tracks ----
    t = db.CreateTableDef("tracks")
    _add_field(t, "id", DB_LONG)
    _add_field(t, "title", DB_TEXT, 255, required=True)
    _add_field(t, "artist_id", DB_LONG, required=True)
    _add_field(t, "album_id", DB_LONG)
    _add_field(t, "duration_seconds", DB_DOUBLE)
    _add_field(t, "file_path", DB_MEMO)
    _add_field(t, "release_year", DB_INTEGER)
    _add_field(t, "spotify_id", DB_TEXT, 50)
    _add_field(t, "is_analyzed", DB_BOOLEAN, default="False")
    _add_field(t, "created_at", DB_DATE, default="Now()")
    _add_field(t, "updated_at", DB_DATE, default="Now()")
    _add_pk_index(t, "id")
    # Add indexes for FK fields
    idx = t.CreateIndex("ix_artist"); fld = idx.CreateField("artist_id"); idx.Fields.Append(fld); t.Indexes.Append(idx)
    idx = t.CreateIndex("ix_album");  fld = idx.CreateField("album_id");  idx.Fields.Append(fld); t.Indexes.Append(idx)
    db.TableDefs.Append(t)
    print("  -> tracks")

    # ---- track_genres ----
    t = db.CreateTableDef("track_genres")
    _add_field(t, "track_id", DB_LONG, required=True)
    _add_field(t, "genre_id", DB_LONG, required=True)
    idx = t.CreateIndex("PrimaryKey"); idx.Primary = True; idx.Unique = True
    for fn in ("track_id", "genre_id"):
        f = idx.CreateField(fn); idx.Fields.Append(f)
    t.Indexes.Append(idx)
    db.TableDefs.Append(t)
    print("  -> track_genres")

    # ---- audio_features ----
    t = db.CreateTableDef("audio_features")
    _add_field(t, "id", DB_LONG)
    _add_field(t, "track_id", DB_LONG, required=True)
    _add_field(t, "tempo", DB_DOUBLE)
    _add_field(t, "beat_strength", DB_DOUBLE)
    _add_field(t, "tempo_stability", DB_DOUBLE)
    _add_field(t, "key_num", DB_INTEGER)
    _add_field(t, "mode", DB_INTEGER)
    _add_field(t, "key_confidence", DB_DOUBLE)
    _add_field(t, "loudness_mean", DB_DOUBLE)
    _add_field(t, "loudness_std", DB_DOUBLE)
    _add_field(t, "dynamic_range", DB_DOUBLE)
    _add_field(t, "brightness", DB_DOUBLE)
    _add_field(t, "warmth", DB_DOUBLE)
    _add_field(t, "energy", DB_DOUBLE)
    _add_field(t, "zero_crossing_rate", DB_DOUBLE)
    _add_field(t, "analyzed_at", DB_DATE, default="Now()")
    _add_pk_index(t, "id")
    db.TableDefs.Append(t)
    print("  -> audio_features")

    # ---- spectral_features ----
    t = db.CreateTableDef("spectral_features")
    _add_field(t, "id", DB_LONG)
    _add_field(t, "track_id", DB_LONG, required=True)
    _add_field(t, "spectral_centroid_mean", DB_DOUBLE)
    _add_field(t, "spectral_centroid_std", DB_DOUBLE)
    _add_field(t, "spectral_bandwidth_mean", DB_DOUBLE)
    _add_field(t, "spectral_bandwidth_std", DB_DOUBLE)
    _add_field(t, "spectral_rolloff_mean", DB_DOUBLE)
    _add_field(t, "spectral_rolloff_std", DB_DOUBLE)
    _add_field(t, "spectral_contrast_mean", DB_DOUBLE)
    _add_field(t, "spectral_flatness_mean", DB_DOUBLE)
    _add_field(t, "mfcc_means", DB_MEMO)
    _add_field(t, "mfcc_stds", DB_MEMO)
    _add_field(t, "chroma_mean", DB_MEMO)
    _add_field(t, "analyzed_at", DB_DATE, default="Now()")
    _add_pk_index(t, "id")
    db.TableDefs.Append(t)
    print("  -> spectral_features")

    # ---- style_profiles ----
    t = db.CreateTableDef("style_profiles")
    _add_field(t, "id", DB_LONG)
    _add_field(t, "artist_id", DB_LONG)
    _add_field(t, "genre_id", DB_LONG)
    _add_field(t, "avg_tempo", DB_DOUBLE)
    _add_field(t, "avg_loudness", DB_DOUBLE)
    _add_field(t, "avg_energy", DB_DOUBLE)
    _add_field(t, "avg_brightness", DB_DOUBLE)
    _add_field(t, "avg_warmth", DB_DOUBLE)
    _add_field(t, "dominant_key", DB_INTEGER)
    _add_field(t, "dominant_mode", DB_INTEGER)
    _add_field(t, "track_count", DB_LONG, default="0")
    _add_field(t, "computed_at", DB_DATE, default="Now()")
    _add_pk_index(t, "id")
    db.TableDefs.Append(t)
    print("  -> style_profiles")

    # ---- analysis_runs ----
    t = db.CreateTableDef("analysis_runs")
    _add_field(t, "id", DB_LONG)
    _add_field(t, "track_id", DB_LONG, required=True)
    _add_field(t, "status", DB_TEXT, 20, default="'pending'")
    _add_field(t, "error_message", DB_MEMO)
    _add_field(t, "duration_ms", DB_LONG)
    _add_field(t, "started_at", DB_DATE, default="Now()")
    _add_field(t, "completed_at", DB_DATE)
    _add_pk_index(t, "id")
    db.TableDefs.Append(t)
    print("  -> analysis_runs")

    print("[OK] All 9 tables created.")


# ---------------------------------------------------------------------------
# 3. Create table relationships (foreign keys)
# ---------------------------------------------------------------------------

def create_relationships(access):
    db = access.CurrentDb()
    relations = db.Relations
    print("[INFO] Creating relationships...")

    rels = [
        ("rel_albums_artist",  "artists",  "id", "albums",          "artist_id"),
        ("rel_tracks_artist",  "artists",  "id", "tracks",          "artist_id"),
        ("rel_tracks_album",   "albums",   "id", "tracks",          "album_id"),
        ("rel_tg_track",       "tracks",   "id", "track_genres",    "track_id"),
        ("rel_tg_genre",       "genres",   "id", "track_genres",    "genre_id"),
        ("rel_af_track",       "tracks",   "id", "audio_features",  "track_id"),
        ("rel_sf_track",       "tracks",   "id", "spectral_features","track_id"),
        ("rel_sp_artist",      "artists",  "id", "style_profiles",  "artist_id"),
        ("rel_sp_genre",       "genres",   "id", "style_profiles",  "genre_id"),
        ("rel_ar_track",       "tracks",   "id", "analysis_runs",   "track_id"),
    ]

    for rname, ptable, pfield, ftable, ffield in rels:
        try:
            rel = db.CreateRelation(rname, ptable, ftable, REL_CASCADE)
            fld = rel.CreateField(pfield)
            fld.ForeignName = ffield
            rel.Fields.Append(fld)
            relations.Append(rel)
            print(f"  -> {rname}")
        except Exception as e:
            if "already exists" not in str(e).lower():
                print(f"  [WARN] {rname}: {e}")
    print("[OK] Relationships created.")


# ---------------------------------------------------------------------------
# 4. Import data from SQLite using DAO Execute
# ---------------------------------------------------------------------------

def _q(v):
    """Safely format a value for SQL."""
    if v is None:
        return "Null"
    if isinstance(v, bool):
        return "True" if v else "False"
    if isinstance(v, (int, float)):
        return str(v)
    # String - escape single quotes
    return "'" + str(v).replace("'", "''") + "'"


def _count_rows(db, table):
    """Count rows in an Access table via DAO (holds recordset reference to avoid GC)."""
    rs = db.OpenRecordset(f"SELECT COUNT(*) FROM {table}")
    n = rs.Fields(0).Value
    rs.Close()
    return n


def import_data(access):
    db = access.CurrentDb()
    sq = sqlite3.connect(SQLITE_PATH)
    sq.row_factory = sqlite3.Row
    c = sq.cursor()
    print("[INFO] Importing data from SQLite via DAO...")

    # genres
    c.execute("SELECT id, name, parent_id, description FROM genres ORDER BY id")
    for r in c.fetchall():
        db.Execute(f"INSERT INTO genres (id, name, parent_id, description) VALUES ({_q(r['id'])},{_q(r['name'])},{_q(r['parent_id'])},{_q(r['description'])})")
    n = _count_rows(db, "genres")
    print(f"  -> genres: {n}")

    # artists
    c.execute("SELECT id, name, country, bio, image_url, spotify_id, musicbrainz_id FROM artists ORDER BY id")
    for r in c.fetchall():
        db.Execute(f"INSERT INTO artists (id, name, country, bio, image_url, spotify_id, musicbrainz_id) VALUES ({_q(r['id'])},{_q(r['name'])},{_q(r['country'])},{_q(r['bio'])},{_q(r['image_url'])},{_q(r['spotify_id'])},{_q(r['musicbrainz_id'])})")
    n = _count_rows(db, "artists")
    print(f"  -> artists: {n}")

    # albums
    c.execute("SELECT id, title, artist_id, release_year FROM albums ORDER BY id")
    for r in c.fetchall():
        db.Execute(f"INSERT INTO albums (id, title, artist_id, release_year) VALUES ({_q(r['id'])},{_q(r['title'])},{_q(r['artist_id'])},{_q(r['release_year'])})")
    n = _count_rows(db, "albums")
    print(f"  -> albums: {n}")

    # tracks
    c.execute("SELECT id, title, artist_id, album_id, duration_seconds, file_path, release_year, is_analyzed FROM tracks ORDER BY id")
    for r in c.fetchall():
        db.Execute(f"INSERT INTO tracks (id, title, artist_id, album_id, duration_seconds, file_path, release_year, is_analyzed) VALUES ({_q(r['id'])},{_q(r['title'])},{_q(r['artist_id'])},{_q(r['album_id'])},{_q(r['duration_seconds'])},{_q(r['file_path'])},{_q(r['release_year'])},{_q(bool(r['is_analyzed']))})")
    n = _count_rows(db, "tracks")
    print(f"  -> tracks: {n}")

    # track_genres
    c.execute("SELECT track_id, genre_id FROM track_genres")
    for r in c.fetchall():
        try:
            db.Execute(f"INSERT INTO track_genres (track_id, genre_id) VALUES ({r['track_id']},{r['genre_id']})")
        except Exception:
            pass
    n = _count_rows(db, "track_genres")
    print(f"  -> track_genres: {n}")

    # audio_features
    c.execute("SELECT id, track_id, tempo, beat_strength, tempo_stability, [key], mode, key_confidence, loudness_mean, loudness_std, dynamic_range, brightness, warmth, energy, zero_crossing_rate FROM audio_features ORDER BY id")
    for r in c.fetchall():
        db.Execute(
            f"INSERT INTO audio_features (id, track_id, tempo, beat_strength, tempo_stability, key_num, mode, key_confidence, loudness_mean, loudness_std, dynamic_range, brightness, warmth, energy, zero_crossing_rate) VALUES ("
            f"{_q(r['id'])},{_q(r['track_id'])},{_q(r['tempo'])},{_q(r['beat_strength'])},{_q(r['tempo_stability'])},"
            f"{_q(r['key'])},{_q(r['mode'])},{_q(r['key_confidence'])},{_q(r['loudness_mean'])},{_q(r['loudness_std'])},"
            f"{_q(r['dynamic_range'])},{_q(r['brightness'])},{_q(r['warmth'])},{_q(r['energy'])},{_q(r['zero_crossing_rate'])})"
        )
    n = _count_rows(db, "audio_features")
    print(f"  -> audio_features: {n}")

    # spectral_features
    c.execute("SELECT id, track_id, spectral_centroid_mean, spectral_centroid_std, spectral_bandwidth_mean, spectral_bandwidth_std, spectral_rolloff_mean, spectral_rolloff_std, spectral_contrast_mean, spectral_flatness_mean, mfcc_means, mfcc_stds, chroma_mean FROM spectral_features ORDER BY id")
    for r in c.fetchall():
        db.Execute(
            f"INSERT INTO spectral_features (id, track_id, spectral_centroid_mean, spectral_centroid_std, spectral_bandwidth_mean, spectral_bandwidth_std, spectral_rolloff_mean, spectral_rolloff_std, spectral_contrast_mean, spectral_flatness_mean, mfcc_means, mfcc_stds, chroma_mean) VALUES ("
            f"{_q(r['id'])},{_q(r['track_id'])},{_q(r['spectral_centroid_mean'])},{_q(r['spectral_centroid_std'])},"
            f"{_q(r['spectral_bandwidth_mean'])},{_q(r['spectral_bandwidth_std'])},{_q(r['spectral_rolloff_mean'])},{_q(r['spectral_rolloff_std'])},"
            f"{_q(r['spectral_contrast_mean'])},{_q(r['spectral_flatness_mean'])},{_q(r['mfcc_means'])},{_q(r['mfcc_stds'])},{_q(r['chroma_mean'])})"
        )
    n = _count_rows(db, "spectral_features")
    print(f"  -> spectral_features: {n}")

    # style_profiles
    c.execute("SELECT id, artist_id, genre_id, avg_tempo, avg_loudness, avg_energy, avg_brightness, avg_warmth, dominant_key, dominant_mode, track_count FROM style_profiles ORDER BY id")
    for r in c.fetchall():
        db.Execute(
            f"INSERT INTO style_profiles (id, artist_id, genre_id, avg_tempo, avg_loudness, avg_energy, avg_brightness, avg_warmth, dominant_key, dominant_mode, track_count) VALUES ("
            f"{_q(r['id'])},{_q(r['artist_id'])},{_q(r['genre_id'])},{_q(r['avg_tempo'])},{_q(r['avg_loudness'])},"
            f"{_q(r['avg_energy'])},{_q(r['avg_brightness'])},{_q(r['avg_warmth'])},{_q(r['dominant_key'])},{_q(r['dominant_mode'])},{_q(r['track_count'])})"
        )
    n = _count_rows(db, "style_profiles")
    print(f"  -> style_profiles: {n}")

    sq.close()
    print("[OK] Data import complete.")


# ---------------------------------------------------------------------------
# 5. Create saved queries
# ---------------------------------------------------------------------------

QUERIES = {
    "qry_TracksByArtist": (
        """SELECT t.id, t.title, ar.name AS artist_name, al.title AS album_title,
                  t.release_year, t.duration_seconds,
                  af.tempo, af.key_num, af.mode, af.loudness_mean,
                  af.energy, af.brightness, af.warmth
           FROM ((tracks t
                  INNER JOIN artists ar ON t.artist_id = ar.id)
                  LEFT JOIN albums al ON t.album_id = al.id)
                  INNER JOIN audio_features af ON t.id = af.track_id
           WHERE t.artist_id = [Enter Artist ID:]
           ORDER BY t.title"""
    ),
    "qry_GenreAverageFeatures": (
        """SELECT g.name AS genre_name,
                  AVG(af.tempo) AS avg_tempo,
                  AVG(af.loudness_mean) AS avg_loudness,
                  AVG(af.energy) AS avg_energy,
                  AVG(af.brightness) AS avg_brightness,
                  AVG(af.warmth) AS avg_warmth,
                  COUNT(t.id) AS track_count
           FROM (genres g
                 INNER JOIN track_genres tg ON g.id = tg.genre_id)
                 INNER JOIN (tracks t
                 INNER JOIN audio_features af ON t.id = af.track_id)
                 ON t.id = tg.track_id
           GROUP BY g.name
           ORDER BY g.name"""
    ),
    "qry_CompareTwoTracks": (
        """SELECT t.id, t.title, ar.name AS artist,
                  af.tempo, af.key_num, af.mode,
                  af.loudness_mean, af.energy, af.brightness, af.warmth,
                  af.beat_strength, af.dynamic_range, af.zero_crossing_rate
           FROM (tracks t
                 INNER JOIN artists ar ON t.artist_id = ar.id)
                 INNER JOIN audio_features af ON t.id = af.track_id
           WHERE t.id = [Track ID 1:] OR t.id = [Track ID 2:]
           ORDER BY t.id"""
    ),
    "qry_LoudestTracks": (
        """SELECT TOP 10 t.title, ar.name AS artist,
                  af.loudness_mean, af.energy, af.tempo, af.brightness
           FROM (tracks t
                 INNER JOIN artists ar ON t.artist_id = ar.id)
                 INNER JOIN audio_features af ON t.id = af.track_id
           ORDER BY af.loudness_mean DESC"""
    ),
    "qry_TempoByDecade": (
        """SELECT INT(t.release_year / 10) * 10 AS decade,
                  AVG(af.tempo) AS avg_tempo,
                  AVG(af.energy) AS avg_energy,
                  AVG(af.loudness_mean) AS avg_loudness,
                  COUNT(t.id) AS track_count
           FROM tracks t
           INNER JOIN audio_features af ON t.id = af.track_id
           WHERE t.release_year IS NOT NULL
           GROUP BY INT(t.release_year / 10) * 10
           ORDER BY INT(t.release_year / 10) * 10"""
    ),
    "qry_ArtistStyleProfiles": (
        """SELECT ar.name AS artist_name, ar.country,
                  sp.avg_tempo, sp.avg_loudness, sp.avg_energy,
                  sp.avg_brightness, sp.avg_warmth,
                  sp.dominant_key, sp.dominant_mode, sp.track_count
           FROM artists ar
           INNER JOIN style_profiles sp ON ar.id = sp.artist_id
           ORDER BY ar.name"""
    ),
    "qry_AllTracksWithFeatures": (
        """SELECT t.id, t.title, ar.name AS artist, al.title AS album,
                  t.release_year, t.duration_seconds,
                  af.tempo, af.key_num, af.mode, af.loudness_mean,
                  af.energy, af.brightness, af.warmth,
                  af.beat_strength, af.dynamic_range, af.zero_crossing_rate
           FROM ((tracks t
                  INNER JOIN artists ar ON t.artist_id = ar.id)
                  LEFT JOIN albums al ON t.album_id = al.id)
                  INNER JOIN audio_features af ON t.id = af.track_id
           WHERE t.is_analyzed = True
           ORDER BY ar.name, t.title"""
    ),
}


def create_queries(access):
    db = access.CurrentDb()
    qdefs = db.QueryDefs
    print("[INFO] Creating saved queries...")
    for qname, sql in QUERIES.items():
        try:
            try:
                qdefs.Delete(qname)
            except Exception:
                pass
            db.CreateQueryDef(qname, sql)
            print(f"  -> {qname}")
        except Exception as e:
            print(f"  [WARN] {qname}: {e}")
    print("[OK] Queries created.")


# ---------------------------------------------------------------------------
# 6. VBA Modules
# ---------------------------------------------------------------------------

VBA_ANALYTICS = (
    "Option Compare Database\r\n"
    "Option Explicit\r\n\r\n"
    "' SonicLens - mod_Analytics\r\n"
    "' Integration with Python Flask REST API\r\n\r\n"
    "Private Const API_BASE As String = \"http://localhost:5000/api/v1\"\r\n\r\n"
    "Public Function GetDashboardOverview() As String\r\n"
    "    Dim http As Object\r\n"
    "    Set http = CreateObject(\"MSXML2.XMLHTTP\")\r\n"
    "    On Error GoTo ErrHandler\r\n"
    "    http.Open \"GET\", API_BASE & \"/dashboard/overview\", False\r\n"
    "    http.Send\r\n"
    "    GetDashboardOverview = http.responseText\r\n"
    "    Exit Function\r\n"
    "ErrHandler:\r\n"
    "    GetDashboardOverview = \"{error: Flask API not running}\"\r\n"
    "End Function\r\n\r\n"
    "Public Function AnalyzeTrack(trackId As Long) As String\r\n"
    "    Dim http As Object\r\n"
    "    Set http = CreateObject(\"MSXML2.XMLHTTP\")\r\n"
    "    On Error GoTo ErrHandler\r\n"
    "    http.Open \"POST\", API_BASE & \"/tracks/\" & trackId & \"/analyze\", False\r\n"
    "    http.setRequestHeader \"Content-Type\", \"application/json\"\r\n"
    "    http.Send \"{}\"\r\n"
    "    AnalyzeTrack = http.responseText\r\n"
    "    Exit Function\r\n"
    "ErrHandler:\r\n"
    "    AnalyzeTrack = \"{error: Analysis failed}\"\r\n"
    "End Function\r\n\r\n"
    "Public Sub RefreshAllArtistProfiles()\r\n"
    "    Dim rs As DAO.Recordset\r\n"
    "    Set rs = CurrentDb().OpenRecordset(\"SELECT id, name FROM artists ORDER BY name\")\r\n"
    "    Dim refreshed As Integer\r\n"
    "    refreshed = 0\r\n"
    "    Do While Not rs.EOF\r\n"
    "        Dim result As String\r\n"
    "        Dim http As Object\r\n"
    "        Set http = CreateObject(\"MSXML2.XMLHTTP\")\r\n"
    "        On Error Resume Next\r\n"
    "        http.Open \"GET\", API_BASE & \"/artists/\" & rs!id & \"/profile\", False\r\n"
    "        http.Send\r\n"
    "        If Err.Number = 0 Then refreshed = refreshed + 1\r\n"
    "        On Error GoTo 0\r\n"
    "        rs.MoveNext\r\n"
    "    Loop\r\n"
    "    rs.Close\r\n"
    "    MsgBox \"Refreshed profiles for \" & refreshed & \" artists.\", vbInformation, \"SonicLens\"\r\n"
    "End Sub\r\n"
)

VBA_VALIDATION = (
    "Option Compare Database\r\n"
    "Option Explicit\r\n\r\n"
    "' SonicLens - mod_DataValidation\r\n\r\n"
    "Public Function ValidateTrackTitle(title As String) As Boolean\r\n"
    "    title = Trim(title)\r\n"
    "    If Len(title) = 0 Then\r\n"
    "        MsgBox \"Track title cannot be empty.\", vbExclamation, \"Validation Error\"\r\n"
    "        ValidateTrackTitle = False\r\n"
    "    ElseIf Len(title) > 255 Then\r\n"
    "        MsgBox \"Track title is too long (max 255 chars).\", vbExclamation, \"Validation Error\"\r\n"
    "        ValidateTrackTitle = False\r\n"
    "    Else\r\n"
    "        ValidateTrackTitle = True\r\n"
    "    End If\r\n"
    "End Function\r\n\r\n"
    "Public Function ValidateReleaseYear(yr As Variant) As Boolean\r\n"
    "    If IsNull(yr) Or yr = \"\" Then\r\n"
    "        ValidateReleaseYear = True\r\n"
    "        Exit Function\r\n"
    "    End If\r\n"
    "    If Not IsNumeric(yr) Then\r\n"
    "        MsgBox \"Release year must be a number.\", vbExclamation, \"Validation Error\"\r\n"
    "        ValidateReleaseYear = False\r\n"
    "        Exit Function\r\n"
    "    End If\r\n"
    "    Dim y As Integer\r\n"
    "    y = CInt(yr)\r\n"
    "    If y < 1900 Or y > 2100 Then\r\n"
    "        MsgBox \"Release year must be between 1900 and 2100.\", vbExclamation, \"Validation Error\"\r\n"
    "        ValidateReleaseYear = False\r\n"
    "    Else\r\n"
    "        ValidateReleaseYear = True\r\n"
    "    End If\r\n"
    "End Function\r\n\r\n"
    "Public Function GetOrCreateArtist(artistName As String, country As String) As Long\r\n"
    "    Dim db As DAO.Database\r\n"
    "    Set db = CurrentDb()\r\n"
    "    Dim rs As DAO.Recordset\r\n"
    "    Set rs = db.OpenRecordset(\"SELECT id FROM artists WHERE name='\" & Replace(artistName, \"'\", \"''\") & \"'\")\r\n"
    "    If Not rs.EOF Then\r\n"
    "        GetOrCreateArtist = rs!id\r\n"
    "        rs.Close\r\n"
    "    Else\r\n"
    "        rs.Close\r\n"
    "        Dim maxId As Long\r\n"
    "        maxId = Nz(DMax(\"id\", \"artists\"), 0) + 1\r\n"
    "        db.Execute \"INSERT INTO artists (id, name, country) VALUES (\" & maxId & \", '\" & Replace(artistName, \"'\", \"''\") & \"', '\" & country & \"')\"\r\n"
    "        GetOrCreateArtist = maxId\r\n"
    "    End If\r\n"
    "End Function\r\n"
)

VBA_WORKFLOW = (
    "Option Compare Database\r\n"
    "Option Explicit\r\n\r\n"
    "' SonicLens - mod_WorkflowManager\r\n"
    "' Automates the workflow between Python feature extraction and Access storage\r\n\r\n"
    "Public Sub WorkflowAddAndAnalyzeTrack(title As String, artistName As String, country As String, _\r\n"
    "        albumTitle As String, releaseYear As Variant, filePath As String, genreNames As String)\r\n"
    "    If Not ValidateTrackTitle(title) Then Exit Sub\r\n"
    "    If Not ValidateReleaseYear(releaseYear) Then Exit Sub\r\n"
    "    Dim artistId As Long\r\n"
    "    artistId = GetOrCreateArtist(artistName, country)\r\n"
    "    Dim db As DAO.Database\r\n"
    "    Set db = CurrentDb()\r\n"
    "    Dim newTrackId As Long\r\n"
    "    newTrackId = Nz(DMax(\"id\", \"tracks\"), 0) + 1\r\n"
    "    Dim yearSQL As String\r\n"
    "    yearSQL = IIf(IsNull(releaseYear) Or releaseYear = \"\", \"Null\", CStr(CInt(releaseYear)))\r\n"
    "    db.Execute \"INSERT INTO tracks (id, title, artist_id, release_year, file_path, is_analyzed) \" & _\r\n"
    "        \"VALUES (\" & newTrackId & \", '\" & Replace(title,\"'\",\"''\") & \"', \" & artistId & \", \" & yearSQL & \", '\" & filePath & \"', False)\"\r\n"
    "    ' Attach genres\r\n"
    "    If Len(Trim(genreNames)) > 0 Then\r\n"
    "        Dim genres() As String\r\n"
    "        genres = Split(genreNames, \",\")\r\n"
    "        Dim g As Variant\r\n"
    "        For Each g In genres\r\n"
    "            Dim gname As String\r\n"
    "            gname = Trim(g)\r\n"
    "            Dim gid As Variant\r\n"
    "            gid = DLookup(\"id\", \"genres\", \"name='\" & Replace(gname,\"'\",\"''\") & \"'\")\r\n"
    "            If Not IsNull(gid) Then\r\n"
    "                On Error Resume Next\r\n"
    "                db.Execute \"INSERT INTO track_genres (track_id, genre_id) VALUES (\" & newTrackId & \",\" & gid & \")\"\r\n"
    "                On Error GoTo 0\r\n"
    "            End If\r\n"
    "        Next g\r\n"
    "    End If\r\n"
    "    ' Log analysis run\r\n"
    "    Dim runId As Long\r\n"
    "    runId = Nz(DMax(\"id\", \"analysis_runs\"), 0) + 1\r\n"
    "    db.Execute \"INSERT INTO analysis_runs (id, track_id, status) VALUES (\" & runId & \",\" & newTrackId & \",'pending')\"\r\n"
    "    ' Trigger analysis via Flask if file path provided\r\n"
    "    If Len(Trim(filePath)) > 0 Then\r\n"
    "        Dim result As String\r\n"
    "        result = AnalyzeTrack(newTrackId)\r\n"
    "        MsgBox \"Track saved (ID: \" & newTrackId & \"). Analysis triggered.\", vbInformation, \"SonicLens\"\r\n"
    "    Else\r\n"
    "        MsgBox \"Track '\" & title & \"' saved (ID: \" & newTrackId & \").\", vbInformation, \"SonicLens\"\r\n"
    "    End If\r\n"
    "    DoCmd.Requery\r\n"
    "End Sub\r\n\r\n"
    "Public Sub BulkAnalyzeUnanalyzedTracks()\r\n"
    "    Dim rs As DAO.Recordset\r\n"
    "    Set rs = CurrentDb().OpenRecordset(\"SELECT id, title FROM tracks WHERE is_analyzed=False AND Len(file_path)>0\")\r\n"
    "    If rs.EOF Then\r\n"
    "        MsgBox \"All tracks with audio files are already analyzed.\", vbInformation, \"SonicLens\"\r\n"
    "        rs.Close\r\n"
    "        Exit Sub\r\n"
    "    End If\r\n"
    "    Dim count As Integer\r\n"
    "    count = 0\r\n"
    "    Do While Not rs.EOF\r\n"
    "        Dim result As String\r\n"
    "        result = AnalyzeTrack(rs!id)\r\n"
    "        If InStr(result, \"error\") = 0 Then count = count + 1\r\n"
    "        rs.MoveNext\r\n"
    "    Loop\r\n"
    "    rs.Close\r\n"
    "    MsgBox \"Bulk analysis complete. \" & count & \" tracks analyzed.\", vbInformation, \"SonicLens\"\r\n"
    "End Sub\r\n\r\n"
    "Public Sub ExportToCSVForPowerBI()\r\n"
    "    Dim exportPath As String\r\n"
    "    exportPath = CurrentProject.Path & Chr(92) & \"exports\" & Chr(92)\r\n"
    "    If Dir(exportPath, vbDirectory) = \"\" Then MkDir exportPath\r\n"
    "    DoCmd.TransferText acExportDelim, , \"qry_AllTracksWithFeatures\", exportPath & \"all_tracks_features.csv\", True\r\n"
    "    DoCmd.TransferText acExportDelim, , \"qry_GenreAverageFeatures\", exportPath & \"genre_averages.csv\", True\r\n"
    "    DoCmd.TransferText acExportDelim, , \"qry_ArtistStyleProfiles\", exportPath & \"artist_profiles.csv\", True\r\n"
    "    MsgBox \"Exported 3 CSV files to: \" & exportPath, vbInformation, \"Export Complete\"\r\n"
    "End Sub\r\n"
)


def add_vba_modules(access):
    vba = access.VBE
    project = vba.ActiveVBProject
    print("[INFO] Adding VBA modules...")
    modules = [
        ("mod_Analytics", VBA_ANALYTICS),
        ("mod_DataValidation", VBA_VALIDATION),
        ("mod_WorkflowManager", VBA_WORKFLOW),
    ]
    for mod_name, code in modules:
        try:
            try:
                project.VBComponents.Remove(project.VBComponents(mod_name))
            except Exception:
                pass
            comp = project.VBComponents.Add(1)  # vbext_ct_StdModule
            comp.Name = mod_name
            comp.CodeModule.AddFromString(code)
            print(f"  -> {mod_name}")
        except Exception as e:
            print(f"  [WARN] {mod_name}: {e}")
    print("[OK] VBA modules added.")


# ---------------------------------------------------------------------------
# 7. Create Access Forms
# ---------------------------------------------------------------------------

# acForm constant
AC_FORM = 4
AC_SAVE_YES = 1

def _close_form(access, form_name):
    try:
        access.DoCmd.Close(AC_FORM, form_name, AC_SAVE_YES)
    except Exception:
        try:
            access.DoCmd.Save(AC_FORM, form_name)
        except Exception:
            pass


def _add_label(frm, name, caption, left, top, width, height,
               font_size=9, bold=False, color=None):
    try:
        lbl = frm.Controls.Add("Forms.Label.1", -1, True)
        lbl.Name = name
        lbl.Caption = caption
        lbl.Left = left; lbl.Top = top
        lbl.Width = width; lbl.Height = height
        lbl.FontSize = font_size
        lbl.FontBold = bold
        if color is not None:
            lbl.ForeColor = color
        return lbl
    except Exception:
        return None


def _add_textbox(frm, name, left, top, width, height):
    try:
        txt = frm.Controls.Add("Forms.TextBox.1", -1, True)
        txt.Name = name
        txt.Left = left; txt.Top = top
        txt.Width = width; txt.Height = height
        return txt
    except Exception:
        return None


def _add_button(frm, name, caption, left, top, width, height, bold=False):
    try:
        btn = frm.Controls.Add("Forms.CommandButton.1", -1, True)
        btn.Name = name
        btn.Caption = caption
        btn.Left = left; btn.Top = top
        btn.Width = width; btn.Height = height
        btn.FontBold = bold
        return btn
    except Exception:
        return None


def _add_vba(frm, code):
    try:
        mod = frm.Module
        mod.AddFromString(code)
    except Exception as e:
        pass


def create_main_nav(access):
    frm = access.CreateForm()
    frm.Caption = "SonicLens - Musical Feature Analysis"
    frm.ScrollBars = 0
    frm.RecordSelectors = False
    frm.NavigationButtons = False
    frm.Width = 9000

    _add_label(frm, "lblTitle", "SonicLens", 300, 150, 5000, 700, 24, True, 4210752)
    _add_label(frm, "lblSub", "Musical Feature Analysis & Style Profiling | BCIS 6395",
               300, 900, 7000, 350, 10, False, 6710886)

    btn_data = [
        ("cmdLib",     "Track Library",       "frm_TrackLibrary",    1300),
        ("cmdUpload",  "Upload Track",         "frm_TrackUpload",     1900),
        ("cmdAnalyze", "Analyze Features",     "frm_FeatureAnalysis", 2500),
        ("cmdCompare", "Compare Artists",      "frm_ArtistComparison",3100),
        ("cmdDash",    "Dashboard Summary",    "frm_Dashboard",       3700),
    ]
    for btn_name, caption, target, top in btn_data:
        _add_button(frm, btn_name, caption, 300, top, 3200, 480, True)

    _add_button(frm, "cmdQuit", "Exit SonicLens", 300, 4400, 3200, 480)

    _add_vba(frm, (
        "Private Sub cmdLib_Click()\r\n    DoCmd.OpenForm \"frm_TrackLibrary\"\r\nEnd Sub\r\n"
        "Private Sub cmdUpload_Click()\r\n    DoCmd.OpenForm \"frm_TrackUpload\"\r\nEnd Sub\r\n"
        "Private Sub cmdAnalyze_Click()\r\n    DoCmd.OpenForm \"frm_FeatureAnalysis\"\r\nEnd Sub\r\n"
        "Private Sub cmdCompare_Click()\r\n    DoCmd.OpenForm \"frm_ArtistComparison\"\r\nEnd Sub\r\n"
        "Private Sub cmdDash_Click()\r\n    DoCmd.OpenForm \"frm_Dashboard\"\r\nEnd Sub\r\n"
        "Private Sub cmdQuit_Click()\r\n    DoCmd.Quit\r\nEnd Sub\r\n"
    ))

    _close_form(access, "frm_Main")
    print("  -> frm_Main (Main Navigation Switchboard)")


def create_track_library(access):
    frm = access.CreateForm()
    frm.Caption = "Track Library - Browse & Filter"
    frm.RecordSource = "qry_AllTracksWithFeatures"
    frm.DefaultView = 2  # Datasheet
    frm.AllowEdits = False
    frm.AllowDeletions = False
    frm.AllowAdditions = False

    _add_label(frm, "lblFilter", "Filter by Artist:", 100, 100, 1600, 300, 9, True)
    _add_textbox(frm, "txtFilter", 1800, 100, 2200, 300)
    _add_button(frm, "cmdFilter", "Apply Filter", 4100, 100, 1500, 300)
    _add_button(frm, "cmdShowAll", "Show All", 5700, 100, 1200, 300)

    _add_vba(frm, (
        "Private Sub cmdFilter_Click()\r\n"
        "    Dim v As String\r\n"
        "    v = Nz(Me.txtFilter, \"\")\r\n"
        "    If Len(v) > 0 Then\r\n"
        "        Me.Filter = \"artist Like '*\" & Replace(v, \"'\", \"''\") & \"*'\"\r\n"
        "        Me.FilterOn = True\r\n"
        "    End If\r\n"
        "End Sub\r\n"
        "Private Sub cmdShowAll_Click()\r\n"
        "    Me.txtFilter = \"\"\r\n"
        "    Me.FilterOn = False\r\n"
        "End Sub\r\n"
    ))

    _close_form(access, "frm_TrackLibrary")
    print("  -> frm_TrackLibrary (Track Browse & Filter)")


def create_track_upload(access):
    frm = access.CreateForm()
    frm.Caption = "Upload Track Metadata"
    frm.ScrollBars = 0
    frm.RecordSelectors = False
    frm.NavigationButtons = False
    frm.Width = 8500

    rows = [
        ("lblTitle",   "txtTitle",      "Track Title *:",       100),
        ("lblArtist",  "txtArtist",     "Artist Name *:",       600),
        ("lblCountry", "txtCountry",    "Country (e.g. US):",   1100),
        ("lblAlbum",   "txtAlbum",      "Album Title:",         1600),
        ("lblYear",    "txtYear",       "Release Year:",        2100),
        ("lblGenres",  "txtGenres",     "Genres (comma-sep.):", 2600),
        ("lblFile",    "txtFile",       "Audio File Path:",     3100),
    ]
    for ln, tn, cap, top in rows:
        _add_label(frm, ln, cap, 100, top, 2000, 320, 9, True)
        _add_textbox(frm, tn, 2200, top, 5500, 320)

    _add_button(frm, "cmdSave", "Save & Analyze Track", 2200, 3700, 2800, 520, True)
    _add_button(frm, "cmdClear", "Clear Form", 5100, 3700, 1800, 520)

    _add_vba(frm, (
        "Private Sub cmdSave_Click()\r\n"
        "    If Not ValidateTrackTitle(Nz(Me.txtTitle, \"\")) Then Exit Sub\r\n"
        "    If Not ValidateReleaseYear(Nz(Me.txtYear, Null)) Then Exit Sub\r\n"
        "    Call WorkflowAddAndAnalyzeTrack( _\r\n"
        "        Nz(Me.txtTitle, \"\"), Nz(Me.txtArtist, \"\"), _\r\n"
        "        Nz(Me.txtCountry, \"\"), Nz(Me.txtAlbum, \"\"), _\r\n"
        "        Nz(Me.txtYear, Null), Nz(Me.txtFile, \"\"), Nz(Me.txtGenres, \"\"))\r\n"
        "End Sub\r\n"
        "Private Sub cmdClear_Click()\r\n"
        "    Me.txtTitle = \"\": Me.txtArtist = \"\": Me.txtCountry = \"\"\r\n"
        "    Me.txtAlbum = \"\": Me.txtYear = \"\": Me.txtGenres = \"\": Me.txtFile = \"\"\r\n"
        "End Sub\r\n"
    ))

    _close_form(access, "frm_TrackUpload")
    print("  -> frm_TrackUpload (Track Metadata Upload)")


def create_feature_analysis(access):
    frm = access.CreateForm()
    frm.Caption = "Feature Analysis"
    frm.RecordSelectors = False
    frm.NavigationButtons = False
    frm.Width = 9000

    _add_label(frm, "lblTitle", "Feature Analysis & Import", 100, 100, 5000, 550, 16, True, 4210752)
    _add_label(frm, "lblInstr",
               "Enter a Track ID to trigger Python feature extraction via the Flask API.",
               100, 700, 8000, 320, 9)
    _add_label(frm, "lblId", "Track ID:", 100, 1200, 1200, 320, 9, True)
    _add_textbox(frm, "txtTrackID", 1400, 1200, 1200, 320)
    _add_button(frm, "cmdAnalyze", "Analyze This Track", 1400, 1700, 2500, 480, True)
    _add_button(frm, "cmdBulk", "Bulk Analyze All Unanalyzed", 4000, 1700, 3200, 480)
    _add_button(frm, "cmdExport", "Export CSV for Power BI", 1400, 2350, 2800, 480)
    _add_button(frm, "cmdRefreshProfiles", "Refresh Artist Style Profiles", 4300, 2350, 3200, 480)

    _add_label(frm, "lblSep", "Summary Statistics:", 100, 3100, 2000, 320, 9, True)
    _add_label(frm, "lblStats", "(click Refresh to load)", 100, 3500, 8000, 1200, 9, False, 6710886)
    _add_button(frm, "cmdRefreshStats", "Refresh Stats", 100, 4800, 2000, 400)

    _add_vba(frm, (
        "Private Sub cmdAnalyze_Click()\r\n"
        "    Dim tid As Variant\r\n"
        "    tid = Nz(Me.txtTrackID, \"\")\r\n"
        "    If Not IsNumeric(tid) Or Len(tid) = 0 Then\r\n"
        "        MsgBox \"Please enter a valid Track ID.\", vbExclamation, \"SonicLens\"\r\n"
        "        Exit Sub\r\n"
        "    End If\r\n"
        "    Dim result As String\r\n"
        "    result = AnalyzeTrack(CLng(tid))\r\n"
        "    If InStr(result, \"error\") > 0 Then\r\n"
        "        MsgBox \"Analysis error. Ensure Flask API is running: python backend/app.py\", vbExclamation, \"SonicLens\"\r\n"
        "    Else\r\n"
        "        MsgBox \"Analysis complete for Track ID \" & tid & \"!\", vbInformation, \"SonicLens\"\r\n"
        "    End If\r\n"
        "End Sub\r\n"
        "Private Sub cmdBulk_Click()\r\n"
        "    If MsgBox(\"Analyze all tracks with audio files?\", vbYesNo, \"Confirm\") = vbYes Then\r\n"
        "        Call BulkAnalyzeUnanalyzedTracks\r\n"
        "    End If\r\n"
        "End Sub\r\n"
        "Private Sub cmdExport_Click()\r\n"
        "    Call ExportToCSVForPowerBI\r\n"
        "End Sub\r\n"
        "Private Sub cmdRefreshProfiles_Click()\r\n"
        "    Call RefreshAllArtistProfiles\r\n"
        "End Sub\r\n"
        "Private Sub cmdRefreshStats_Click()\r\n"
        "    Dim db As DAO.Database\r\n"
        "    Set db = CurrentDb()\r\n"
        "    Dim tot As Long, ana As Long\r\n"
        "    tot = Nz(DCount(\"id\", \"tracks\"), 0)\r\n"
        "    ana = Nz(DCount(\"id\", \"tracks\", \"is_analyzed=True\"), 0)\r\n"
        "    Dim avgTempo As Double, avgLoud As Double, avgEnergy As Double\r\n"
        "    avgTempo = Nz(DAvg(\"tempo\", \"audio_features\"), 0)\r\n"
        "    avgLoud = Nz(DAvg(\"loudness_mean\", \"audio_features\"), 0)\r\n"
        "    avgEnergy = Nz(DAvg(\"energy\", \"audio_features\"), 0)\r\n"
        "    Me.lblStats.Caption = _\r\n"
        "        \"Total Tracks: \" & tot & \"  |  Analyzed: \" & ana & Chr(13) & _\r\n"
        "        \"Avg Tempo: \" & Format(avgTempo, \"0.0\") & \" BPM  |  \" & _\r\n"
        "        \"Avg Loudness: \" & Format(avgLoud, \"0.0\") & \" dB  |  \" & _\r\n"
        "        \"Avg Energy: \" & Format(avgEnergy, \"0.00000\")\r\n"
        "End Sub\r\n"
    ))

    _close_form(access, "frm_FeatureAnalysis")
    print("  -> frm_FeatureAnalysis (Feature Analysis Trigger)")


def create_artist_comparison(access):
    frm = access.CreateForm()
    frm.Caption = "Artist Style Comparison"
    frm.RecordSelectors = False
    frm.NavigationButtons = False
    frm.Width = 10000

    _add_label(frm, "lblTitle", "Compare Two Artists", 200, 100, 5000, 550, 16, True, 4210752)
    _add_label(frm, "lblHint",
               "Enter Artist IDs (view IDs in Track Library). Click Compare to see side-by-side profiles.",
               200, 700, 9000, 320, 9)
    _add_label(frm, "lblA1", "Artist 1 ID:", 200, 1200, 1400, 320, 9, True)
    _add_textbox(frm, "txtArtist1", 1700, 1200, 1000, 320)
    _add_label(frm, "lblA2", "Artist 2 ID:", 200, 1700, 1400, 320, 9, True)
    _add_textbox(frm, "txtArtist2", 1700, 1700, 1000, 320)
    _add_button(frm, "cmdCompare", "Compare Artists", 1700, 2300, 2500, 520, True)

    res = _add_label(frm, "lblResults",
                     "(Comparison results will appear here after clicking Compare)",
                     200, 3000, 9500, 3000, 9, False, 6710886)
    if res:
        try:
            res.BorderStyle = 1
        except Exception:
            pass

    _add_vba(frm, (
        "Private Sub cmdCompare_Click()\r\n"
        "    Dim id1 As Variant, id2 As Variant\r\n"
        "    id1 = Nz(Me.txtArtist1, \"\")\r\n"
        "    id2 = Nz(Me.txtArtist2, \"\")\r\n"
        "    If Not IsNumeric(id1) Or Not IsNumeric(id2) Or Len(id1) = 0 Or Len(id2) = 0 Then\r\n"
        "        MsgBox \"Enter valid Artist IDs.\", vbExclamation, \"SonicLens\"\r\n"
        "        Exit Sub\r\n"
        "    End If\r\n"
        "    Dim sql As String\r\n"
        "    sql = \"SELECT ar.name, sp.avg_tempo, sp.avg_loudness, sp.avg_energy, \" & _\r\n"
        "          \"sp.avg_brightness, sp.avg_warmth, sp.track_count \" & _\r\n"
        "          \"FROM artists ar INNER JOIN style_profiles sp ON ar.id = sp.artist_id \" & _\r\n"
        "          \"WHERE ar.id IN (\" & CLng(id1) & \",\" & CLng(id2) & \") ORDER BY ar.name\"\r\n"
        "    Dim rs As DAO.Recordset\r\n"
        "    Set rs = CurrentDb().OpenRecordset(sql)\r\n"
        "    If rs.EOF Then\r\n"
        "        Me.lblResults.Caption = \"No style profiles found. Click 'Refresh Artist Style Profiles' in Feature Analysis form.\"\r\n"
        "        rs.Close: Exit Sub\r\n"
        "    End If\r\n"
        "    Dim out As String\r\n"
        "    out = \"ARTIST COMPARISON RESULTS\" & Chr(13) & String(45, \"-\")\r\n"
        "    Do While Not rs.EOF\r\n"
        "        out = out & Chr(13) & Chr(13) & rs!name & \"  (\" & rs!track_count & \" tracks)\"\r\n"
        "        out = out & Chr(13) & \"  Avg Tempo:      \" & Format(Nz(rs!avg_tempo,0),\"0.0\") & \" BPM\"\r\n"
        "        out = out & Chr(13) & \"  Avg Loudness:   \" & Format(Nz(rs!avg_loudness,0),\"0.0\") & \" dB\"\r\n"
        "        out = out & Chr(13) & \"  Avg Energy:     \" & Format(Nz(rs!avg_energy,0),\"0.00000\")\r\n"
        "        out = out & Chr(13) & \"  Avg Brightness: \" & Format(Nz(rs!avg_brightness,0),\"0.00000\")\r\n"
        "        out = out & Chr(13) & \"  Avg Warmth:     \" & Format(Nz(rs!avg_warmth,0),\"0.00000\")\r\n"
        "        rs.MoveNext\r\n"
        "    Loop\r\n"
        "    rs.Close\r\n"
        "    Me.lblResults.Caption = out\r\n"
        "End Sub\r\n"
    ))

    _close_form(access, "frm_ArtistComparison")
    print("  -> frm_ArtistComparison (Artist Style Comparison)")


def create_dashboard(access):
    frm = access.CreateForm()
    frm.Caption = "SonicLens Dashboard"
    frm.RecordSelectors = False
    frm.NavigationButtons = False
    frm.Width = 9500

    _add_label(frm, "lblTitle", "SonicLens — Collection Dashboard", 200, 100, 6000, 600, 20, True, 4210752)
    _add_label(frm, "lblSub", "Live statistics from the Microsoft Access database", 200, 750, 6000, 320, 9)

    kpi_rows = [
        ("lblTracks",   "Total Tracks:",      700),
        ("lblAnalyzed", "Analyzed Tracks:",   1100),
        ("lblArtists",  "Artists:",           1500),
        ("lblGenres",   "Genres:",            1900),
        ("lblTempo",    "Avg Tempo (BPM):",   2300),
        ("lblLoudness", "Avg Loudness (dB):", 2700),
        ("lblEnergy",   "Avg Energy:",        3100),
    ]
    for lname, cap, top in kpi_rows:
        _add_label(frm, lname + "_lbl", cap, 200, top, 2000, 320, 9, True)
        _add_label(frm, lname, "---", 2300, top, 3000, 320, 12, True, 9402567)

    _add_button(frm, "cmdRefresh", "Refresh Dashboard", 200, 3700, 2500, 480, True)
    _add_button(frm, "cmdExportPBI", "Export CSV for Power BI", 2800, 3700, 2800, 480)
    _add_button(frm, "cmdOpenLib", "Open Track Library", 5700, 3700, 2800, 480)

    _add_vba(frm, (
        "Private Sub Form_Load()\r\n    Call RefreshDashboard\r\nEnd Sub\r\n"
        "Private Sub cmdRefresh_Click()\r\n    Call RefreshDashboard\r\nEnd Sub\r\n"
        "Private Sub cmdExportPBI_Click()\r\n    Call ExportToCSVForPowerBI\r\nEnd Sub\r\n"
        "Private Sub cmdOpenLib_Click()\r\n    DoCmd.OpenForm \"frm_TrackLibrary\"\r\nEnd Sub\r\n"
        "Private Sub RefreshDashboard()\r\n"
        "    On Error Resume Next\r\n"
        "    Me.lblTracks.Caption = Nz(DCount(\"id\",\"tracks\"),0)\r\n"
        "    Me.lblAnalyzed.Caption = Nz(DCount(\"id\",\"tracks\",\"is_analyzed=True\"),0) & \" analyzed\"\r\n"
        "    Me.lblArtists.Caption = Nz(DCount(\"id\",\"artists\"),0)\r\n"
        "    Me.lblGenres.Caption = Nz(DCount(\"id\",\"genres\"),0)\r\n"
        "    Me.lblTempo.Caption = Format(Nz(DAvg(\"tempo\",\"audio_features\"),0),\"0.0\") & \" BPM\"\r\n"
        "    Me.lblLoudness.Caption = Format(Nz(DAvg(\"loudness_mean\",\"audio_features\"),0),\"0.0\") & \" dB\"\r\n"
        "    Me.lblEnergy.Caption = Format(Nz(DAvg(\"energy\",\"audio_features\"),0),\"0.00000\")\r\n"
        "    On Error GoTo 0\r\n"
        "End Sub\r\n"
    ))

    _close_form(access, "frm_Dashboard")
    print("  -> frm_Dashboard (Collection KPI Dashboard)")


def create_forms(access):
    print("[INFO] Creating Access forms...")
    create_main_nav(access)
    create_track_library(access)
    create_track_upload(access)
    create_feature_analysis(access)
    create_artist_comparison(access)
    create_dashboard(access)
    print("[OK] All 6 forms created.")


# ---------------------------------------------------------------------------
# 8. Set startup form & app title
# ---------------------------------------------------------------------------

def set_startup(access):
    db = access.CurrentDb()
    props = db.Properties
    for pname, pval in [("StartupForm", "frm_Main"), ("AppTitle", "SonicLens")]:
        try:
            props(pname).Value = pval
        except Exception:
            try:
                p = db.CreateProperty(pname, 10, pval)  # dbText=10
                props.Append(p)
            except Exception:
                pass
    print("[OK] Startup: frm_Main, Title: SonicLens")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=" * 62)
    print("  SonicLens — Microsoft Access Database Builder")
    print("=" * 62)

    if not os.path.exists(SQLITE_PATH):
        print(f"[ERROR] SQLite not found: {SQLITE_PATH}")
        print("  Run: python -m backend.seed")
        sys.exit(1)

    access = create_accdb()
    try:
        create_tables(access)
        create_relationships(access)
        import_data(access)
        create_queries(access)
        add_vba_modules(access)
        create_forms(access)
        set_startup(access)

        print()
        print("=" * 62)
        print(f"[DONE] {ACCDB_PATH}")
        print()
        print("  Tables (9):  genres, artists, albums, tracks, track_genres,")
        print("               audio_features, spectral_features, style_profiles,")
        print("               analysis_runs")
        print("  Queries (7): TracksByArtist, GenreAverageFeatures,")
        print("               CompareTwoTracks, LoudestTracks, TempoByDecade,")
        print("               ArtistStyleProfiles, AllTracksWithFeatures")
        print("  Forms  (6):  frm_Main, frm_TrackLibrary, frm_TrackUpload,")
        print("               frm_FeatureAnalysis, frm_ArtistComparison, frm_Dashboard")
        print("  VBA    (3):  mod_Analytics, mod_DataValidation, mod_WorkflowManager")
        print()
        print("  For Power BI: Get Data -> Access Database -> select SonicLens.accdb")
        print("=" * 62)
    finally:
        try:
            access.CloseCurrentDatabase()
            access.Quit()
        except Exception:
            pass


if __name__ == "__main__":
    sys.path.insert(0, str(PROJECT_ROOT))
    main()
