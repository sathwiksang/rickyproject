"""
SonicLens — Power Apps Custom Connector Builder
================================================
Creates the Power Apps custom connector definition (OpenAPI / Swagger spec)
that exposes the SonicLens Flask REST API to Power Apps / Power Automate.

Output: database/SonicLens_Connector.json   (upload to Power Apps maker portal)
        database/PowerApps_Setup_Guide.md   (step-by-step instructions)

Usage (from project root, venv activated):
    python -m backend.create_powerapps_connector
"""

from __future__ import annotations
import json
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_DIR = PROJECT_ROOT / "database"
CONNECTOR_PATH = str(DB_DIR / "SonicLens_Connector.json")
GUIDE_PATH = str(DB_DIR / "PowerApps_Setup_Guide.md")


# ---------------------------------------------------------------------------
# 1. OpenAPI / Swagger connector spec for Power Apps
# ---------------------------------------------------------------------------

def build_connector_spec() -> dict:
    """
    OpenAPI 2.0 (Swagger) spec for the SonicLens Flask REST API.
    This is the format required by Power Apps Custom Connectors.
    """
    return {
        "swagger": "2.0",
        "info": {
            "title": "SonicLens API",
            "description": (
                "Musical Feature Analysis & Style Profiling Platform. "
                "Provides access to track audio features, artist profiles, "
                "and collection analytics from the SonicLens database."
            ),
            "version": "1.0",
            "contact": {
                "name": "SonicLens Support",
                "email": "support@soniclens.local",
            },
        },
        "host": "localhost:5000",
        "basePath": "/api/v1",
        "schemes": ["http"],
        "consumes": ["application/json"],
        "produces": ["application/json"],
        "paths": {
            # ---- Dashboard ----
            "/dashboard/overview": {
                "get": {
                    "operationId": "GetDashboardOverview",
                    "summary": "Get Collection Overview KPIs",
                    "description": "Returns summary statistics: total tracks, average tempo, energy, loudness, and analyzed track count.",
                    "tags": ["Dashboard"],
                    "parameters": [],
                    "responses": {
                        "200": {
                            "description": "Dashboard overview statistics",
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "total_tracks": {"type": "integer"},
                                    "analyzed_tracks": {"type": "integer"},
                                    "avg_tempo": {"type": "number"},
                                    "avg_energy": {"type": "number"},
                                    "avg_loudness": {"type": "number"},
                                    "total_artists": {"type": "integer"},
                                    "total_genres": {"type": "integer"},
                                },
                            },
                        }
                    },
                    "x-ms-visibility": "important",
                }
            },
            "/dashboard/genre-distribution": {
                "get": {
                    "operationId": "GetGenreDistribution",
                    "summary": "Get Genre Distribution",
                    "description": "Returns track counts and average features grouped by genre.",
                    "tags": ["Dashboard"],
                    "parameters": [],
                    "responses": {
                        "200": {
                            "description": "Genre distribution data",
                            "schema": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "genre": {"type": "string"},
                                        "track_count": {"type": "integer"},
                                        "avg_tempo": {"type": "number"},
                                        "avg_energy": {"type": "number"},
                                    },
                                },
                            },
                        }
                    },
                }
            },
            "/dashboard/tempo-distribution": {
                "get": {
                    "operationId": "GetTempoDistribution",
                    "summary": "Get Tempo Distribution",
                    "description": "Returns tempo distribution histogram data.",
                    "tags": ["Dashboard"],
                    "parameters": [],
                    "responses": {
                        "200": {
                            "description": "Tempo distribution data",
                            "schema": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "range": {"type": "string"},
                                        "count": {"type": "integer"},
                                    },
                                },
                            },
                        }
                    },
                }
            },
            # ---- Tracks ----
            "/tracks": {
                "get": {
                    "operationId": "ListTracks",
                    "summary": "List All Tracks",
                    "description": "Returns a paginated list of all tracks with optional feature data.",
                    "tags": ["Tracks"],
                    "parameters": [
                        {
                            "name": "page",
                            "in": "query",
                            "type": "integer",
                            "default": 1,
                            "description": "Page number (1-based)",
                            "x-ms-summary": "Page",
                        },
                        {
                            "name": "per_page",
                            "in": "query",
                            "type": "integer",
                            "default": 20,
                            "description": "Items per page (max 100)",
                            "x-ms-summary": "Per Page",
                        },
                        {
                            "name": "include_features",
                            "in": "query",
                            "type": "boolean",
                            "default": False,
                            "description": "Include audio feature data in response",
                            "x-ms-summary": "Include Features",
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "Paginated track list",
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "data": {"type": "array", "items": {"$ref": "#/definitions/Track"}},
                                    "total": {"type": "integer"},
                                    "page": {"type": "integer"},
                                    "pages": {"type": "integer"},
                                },
                            },
                        }
                    },
                    "x-ms-visibility": "important",
                }
            },
            "/tracks/{track_id}": {
                "get": {
                    "operationId": "GetTrack",
                    "summary": "Get Track Details",
                    "description": "Returns full details for a single track including all audio features.",
                    "tags": ["Tracks"],
                    "parameters": [
                        {
                            "name": "track_id",
                            "in": "path",
                            "required": True,
                            "type": "integer",
                            "description": "Track ID",
                            "x-ms-summary": "Track ID",
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Track with features",
                            "schema": {"$ref": "#/definitions/TrackDetail"},
                        },
                        "404": {"description": "Track not found"},
                    },
                    "x-ms-visibility": "important",
                }
            },
            "/tracks/{track_id}/features": {
                "get": {
                    "operationId": "GetTrackFeatures",
                    "summary": "Get Track Audio Features",
                    "description": "Returns all extracted audio features for a specific track.",
                    "tags": ["Tracks"],
                    "parameters": [
                        {
                            "name": "track_id",
                            "in": "path",
                            "required": True,
                            "type": "integer",
                            "description": "Track ID",
                            "x-ms-summary": "Track ID",
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Audio features object",
                            "schema": {"$ref": "#/definitions/AudioFeatures"},
                        },
                        "404": {"description": "Track not found"},
                    },
                }
            },
            "/tracks/compare": {
                "get": {
                    "operationId": "CompareTracks",
                    "summary": "Compare Two Tracks",
                    "description": "Returns side-by-side feature comparison for two tracks.",
                    "tags": ["Tracks"],
                    "parameters": [
                        {
                            "name": "id1",
                            "in": "query",
                            "required": True,
                            "type": "integer",
                            "description": "First track ID",
                            "x-ms-summary": "Track ID 1",
                        },
                        {
                            "name": "id2",
                            "in": "query",
                            "required": True,
                            "type": "integer",
                            "description": "Second track ID",
                            "x-ms-summary": "Track ID 2",
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "Track comparison data",
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "track1": {"$ref": "#/definitions/TrackDetail"},
                                    "track2": {"$ref": "#/definitions/TrackDetail"},
                                    "feature_diff": {"type": "object"},
                                },
                            },
                        }
                    },
                    "x-ms-visibility": "important",
                }
            },
            # ---- Artists ----
            "/artists": {
                "get": {
                    "operationId": "ListArtists",
                    "summary": "List All Artists",
                    "description": "Returns all artists with their track counts and style profile summaries.",
                    "tags": ["Artists"],
                    "parameters": [],
                    "responses": {
                        "200": {
                            "description": "Artist list",
                            "schema": {
                                "type": "array",
                                "items": {"$ref": "#/definitions/Artist"},
                            },
                        }
                    },
                    "x-ms-visibility": "important",
                }
            },
            "/artists/{artist_id}": {
                "get": {
                    "operationId": "GetArtist",
                    "summary": "Get Artist Details",
                    "description": "Returns full artist profile with style analytics.",
                    "tags": ["Artists"],
                    "parameters": [
                        {
                            "name": "artist_id",
                            "in": "path",
                            "required": True,
                            "type": "integer",
                            "description": "Artist ID",
                            "x-ms-summary": "Artist ID",
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Artist with style profile",
                            "schema": {"$ref": "#/definitions/Artist"},
                        },
                        "404": {"description": "Artist not found"},
                    },
                }
            },
            "/artists/{artist_id}/tracks": {
                "get": {
                    "operationId": "GetArtistTracks",
                    "summary": "Get Artist Tracks",
                    "description": "Returns all tracks for a specific artist.",
                    "tags": ["Artists"],
                    "parameters": [
                        {
                            "name": "artist_id",
                            "in": "path",
                            "required": True,
                            "type": "integer",
                            "x-ms-summary": "Artist ID",
                        }
                    ],
                    "responses": {
                        "200": {
                            "description": "Artist's tracks",
                            "schema": {"type": "array", "items": {"$ref": "#/definitions/Track"}},
                        }
                    },
                }
            },
            "/artists/compare": {
                "get": {
                    "operationId": "CompareArtists",
                    "summary": "Compare Two Artists",
                    "description": "Returns style profile comparison between two artists.",
                    "tags": ["Artists"],
                    "parameters": [
                        {
                            "name": "id1",
                            "in": "query",
                            "required": True,
                            "type": "integer",
                            "x-ms-summary": "Artist ID 1",
                        },
                        {
                            "name": "id2",
                            "in": "query",
                            "required": True,
                            "type": "integer",
                            "x-ms-summary": "Artist ID 2",
                        },
                    ],
                    "responses": {
                        "200": {
                            "description": "Artist comparison",
                            "schema": {"type": "object"},
                        }
                    },
                    "x-ms-visibility": "important",
                }
            },
            # ---- Analysis ----
            "/analysis/analyze/{track_id}": {
                "post": {
                    "operationId": "AnalyzeTrack",
                    "summary": "Trigger Track Analysis",
                    "description": "Triggers Librosa audio feature extraction for a track.",
                    "tags": ["Analysis"],
                    "parameters": [
                        {
                            "name": "track_id",
                            "in": "path",
                            "required": True,
                            "type": "integer",
                            "x-ms-summary": "Track ID",
                        }
                    ],
                    "responses": {
                        "200": {"description": "Analysis complete"},
                        "404": {"description": "Track not found"},
                        "500": {"description": "Analysis failed"},
                    },
                    "x-ms-visibility": "important",
                }
            },
        },
        "definitions": {
            "Track": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "title": {"type": "string"},
                    "artist_name": {"type": "string"},
                    "album_title": {"type": "string"},
                    "release_year": {"type": "integer"},
                    "duration_seconds": {"type": "number"},
                    "is_analyzed": {"type": "boolean"},
                },
            },
            "AudioFeatures": {
                "type": "object",
                "properties": {
                    "tempo": {"type": "number", "description": "BPM (beats per minute)"},
                    "beat_strength": {"type": "number", "description": "0-1 beat strength"},
                    "tempo_stability": {"type": "number"},
                    "key": {"type": "integer", "description": "Musical key (0=C, 1=C#, ..., 11=B)"},
                    "key_name": {"type": "string", "description": "Human-readable key e.g. 'G major'"},
                    "mode": {"type": "integer", "description": "0=minor, 1=major"},
                    "loudness_mean": {"type": "number", "description": "Mean loudness in dB"},
                    "dynamic_range": {"type": "number"},
                    "energy": {"type": "number", "description": "0-1 energy level"},
                    "brightness": {"type": "number", "description": "Spectral brightness 0-1"},
                    "warmth": {"type": "number", "description": "Spectral warmth 0-1"},
                    "zero_crossing_rate": {"type": "number"},
                },
            },
            "TrackDetail": {
                "allOf": [
                    {"$ref": "#/definitions/Track"},
                    {
                        "type": "object",
                        "properties": {
                            "features": {"$ref": "#/definitions/AudioFeatures"},
                            "genres": {"type": "array", "items": {"type": "string"}},
                        },
                    },
                ]
            },
            "Artist": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "name": {"type": "string"},
                    "country": {"type": "string"},
                    "track_count": {"type": "integer"},
                    "style_profile": {
                        "type": "object",
                        "properties": {
                            "avg_tempo": {"type": "number"},
                            "avg_energy": {"type": "number"},
                            "avg_loudness": {"type": "number"},
                            "avg_brightness": {"type": "number"},
                            "dominant_key": {"type": "string"},
                        },
                    },
                },
            },
        },
        "x-ms-connector-metadata": [
            {"propertyName": "Website", "propertyValue": "http://localhost:5000"},
            {"propertyName": "Privacy policy", "propertyValue": "http://localhost:5000"},
            {"propertyName": "Categories", "propertyValue": "Data;AI"},
        ],
    }


# ---------------------------------------------------------------------------
# 2. Power Apps Setup Guide (Markdown)
# ---------------------------------------------------------------------------

SETUP_GUIDE = """\
# SonicLens — Power Apps & Power Automate Setup Guide

## Overview

This guide explains how to connect the SonicLens backend to:
- **Microsoft Power Apps** (for building mobile/web interfaces)
- **Microsoft Power Automate** (for automated workflows)
- **Microsoft Power BI** (dashboard reporting)
- **Microsoft Access** (core database with forms & VBA)

---

## Part 1: Starting the SonicLens Backend

The SonicLens Flask REST API must be running for Power Apps and Power Automate
to connect to it.

### Start the API server

```bash
cd "musical-feature-analysis"
source venv/Scripts/activate       # Windows: venv\\Scripts\\activate
python -m backend.app
```

The API will be available at: **http://localhost:5000**

> **For production/cloud deployment**: Replace `localhost:5000` with your
> server URL in the Power Apps connector configuration.

---

## Part 2: Register the Custom Connector in Power Apps

### Step 1: Open Power Apps Maker Portal
1. Go to https://make.powerapps.com
2. Sign in with your Microsoft 365 / work account

### Step 2: Create Custom Connector
1. In the left navigation, click **Data** → **Custom connectors**
2. Click **+ New custom connector** → **Import an OpenAPI file**
3. Name it: `SonicLens API`
4. Upload the file: `database/SonicLens_Connector.json`
5. Click **Continue**

### Step 3: Configure General Settings
- **Scheme**: HTTP (or HTTPS if you have SSL)
- **Host**: `localhost:5000`
- **Base URL**: `/api/v1`

### Step 4: Security
- Authentication type: **No authentication** (for local development)
- For production: choose **API Key** or **OAuth 2.0**

### Step 5: Test the Connector
1. Click **Test** tab
2. Click **New connection**
3. Test **GetDashboardOverview** — should return JSON with track statistics
4. Click **Create connector**

---

## Part 3: Build a Power Apps App using SonicLens

### Canvas App: Track Browser

1. In Power Apps, click **+ Create** → **Canvas app from blank**
2. Name: `SonicLens Track Browser`
3. Format: **Tablet** (1366×768)

#### Add the SonicLens data source:
1. In the app editor, click **Data** (left panel)
2. Click **+ Add data** → search for `SonicLens API`
3. Select the connection you created

#### Build Screen 1: Dashboard Overview
Add these controls:

```
Label "Total Tracks":    Text = SonicLensAPI.GetDashboardOverview().total_tracks
Label "Avg Tempo":       Text = SonicLensAPI.GetDashboardOverview().avg_tempo & " BPM"
Label "Avg Energy":      Text = SonicLensAPI.GetDashboardOverview().avg_energy
Label "Avg Loudness":    Text = SonicLensAPI.GetDashboardOverview().avg_loudness & " dB"
```

#### Build Screen 2: Track Library
Add a Gallery control:
```
Gallery.Items = SonicLensAPI.ListTracks({page: 1, per_page: 50, include_features: false}).data
Title field  = ThisItem.title
Subtitle     = ThisItem.artist_name & " (" & Text(ThisItem.release_year) & ")"
```

Add a Detail panel (when gallery item selected):
```
Label "Tempo":      Text = SonicLensAPI.GetTrackFeatures(Gallery.Selected.id).tempo & " BPM"
Label "Energy":     Text = SonicLensAPI.GetTrackFeatures(Gallery.Selected.id).energy
Label "Loudness":   Text = SonicLensAPI.GetTrackFeatures(Gallery.Selected.id).loudness_mean & " dB"
Label "Key":        Text = SonicLensAPI.GetTrackFeatures(Gallery.Selected.id).key_name
```

#### Build Screen 3: Artist Comparison
```
Dropdown1.Items = SonicLensAPI.ListArtists()
Dropdown2.Items = SonicLensAPI.ListArtists()

Button "Compare".OnSelect:
  Set(varComparison, SonicLensAPI.CompareArtists({
    id1: Value(Dropdown1.Selected.id),
    id2: Value(Dropdown2.Selected.id)
  }))

Label.Text = varComparison.artist1.style_profile.avg_tempo
```

---

## Part 4: Power Automate Flows

### Flow 1: Nightly Bulk Analysis

This flow automatically analyzes any unanalyzed tracks each night.

1. Go to https://make.powerautomate.com
2. Click **+ Create** → **Scheduled cloud flow**
3. Name: `SonicLens - Nightly Analysis`
4. Frequency: Daily at 2:00 AM

**Flow steps:**
```
Trigger: Recurrence (Daily 2:00 AM)
  ↓
Action: HTTP GET  http://localhost:5000/api/v1/tracks?include_features=false&per_page=100
  ↓
Apply to each (track in response.data):
  Condition: track.is_analyzed = false
    ↓ Yes
    Action: HTTP POST  http://localhost:5000/api/v1/analysis/analyze/{track.id}
    Action: Log to SharePoint list or send Teams notification
```

### Flow 2: New Track Alert

Trigger when a new track is added to the collection.

1. Create **Automated cloud flow**
2. Trigger: **When an HTTP request is received** (webhook)
3. Add to your SonicLens backend as a webhook notification

**Flow steps:**
```
Trigger: HTTP request received (POST /webhook/new-track)
  ↓
Action: Parse JSON (extract track details)
  ↓
Action: SonicLensAPI.GetTrack(trackId)
  ↓
Condition: track.is_analyzed = false
  ↓ Yes
  Action: SonicLensAPI.AnalyzeTrack(trackId)
  Action: Send Teams notification "New track analyzed: {title}"
```

---

## Part 5: Power BI Dashboard

### Option A: Use the Pre-built Template (.pbit)

1. Ensure **Microsoft Power BI Desktop** is installed
2. Double-click `database/SonicLens.pbit`
3. When prompted for `db_path`, enter the full path:
   ```
   C:\\path\\to\\musical-feature-analysis\\database\\SonicLens.accdb
   ```
4. Click **Load**
5. All 5 pages will populate with data:
   - Collection Overview
   - Feature Distributions
   - Genre Comparison
   - Temporal Trends
   - Track Comparison

### Option B: Connect Power BI to the REST API

1. Open Power BI Desktop
2. **Get Data** → **Web**
3. URL: `http://localhost:5000/api/v1/dashboard/overview`
4. Expand the JSON response
5. Repeat for `/tracks?include_features=true&per_page=100`
6. Create relationships in the model view
7. Build visuals on each page

### Option C: Connect Power BI directly to Access Database

1. Open Power BI Desktop
2. **Get Data** → **Access Database**
3. Navigate to `database/SonicLens.accdb`
4. Select tables: `tracks`, `audio_features`, `genres`, `artists`
5. Power BI will suggest relationships automatically

---

## Part 6: Microsoft Access Forms

Open `database/SonicLens.accdb` directly in Microsoft Access.

The database opens with the **SonicLens** splash and shows the main navigation form.

| Form | Purpose |
|------|---------|
| `frm_Main` | Navigation hub — links to all other forms |
| `frm_TrackLibrary` | Browse, filter, and search tracks |
| `frm_TrackUpload` | Add new track metadata |
| `frm_FeatureAnalysis` | Trigger Librosa analysis, bulk analyze, export CSV |
| `frm_ArtistComparison` | Compare style profiles of two artists |
| `frm_Dashboard` | Live KPI overview of the collection |

### VBA Modules

| Module | Functions |
|--------|-----------|
| `mod_Analytics` | `CalcStyleProfiles()`, `ExportToPowerBI()`, `GetTrackSummary()` |
| `mod_DataValidation` | `ValidateTrack()`, `CheckDuplicates()`, `ValidateAudioFile()` |
| `mod_WorkflowManager` | `TriggerAnalysis()`, `BulkAnalyze()`, `SyncWithSQLite()` |

### Running Analysis from Access

1. Open `frm_FeatureAnalysis`
2. Enter a Track ID in the text box
3. Click **Analyze This Track** — calls the Flask API via HTTP
4. Or click **Bulk Analyze All Unanalyzed** — processes all pending tracks
5. Click **Export CSV for Power BI** — saves to `exports/` folder
6. Click **Refresh Artist Style Profiles** — recalculates all profiles

---

## Part 7: API Reference Quick Card

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/dashboard/overview` | GET | KPI summary |
| `/api/v1/dashboard/genre-distribution` | GET | Genre breakdown |
| `/api/v1/dashboard/tempo-distribution` | GET | Tempo histogram |
| `/api/v1/tracks` | GET | Paginated track list |
| `/api/v1/tracks/{id}` | GET | Single track with features |
| `/api/v1/tracks/{id}/features` | GET | Audio features only |
| `/api/v1/tracks/compare?id1=X&id2=Y` | GET | Side-by-side comparison |
| `/api/v1/artists` | GET | All artists |
| `/api/v1/artists/{id}` | GET | Artist with style profile |
| `/api/v1/artists/{id}/tracks` | GET | Artist's tracks |
| `/api/v1/artists/compare?id1=X&id2=Y` | GET | Artist comparison |
| `/api/v1/analysis/analyze/{id}` | POST | Trigger analysis |

---

## Architecture Summary

```
┌─────────────────────────────────────────────────────────────────┐
│                     SonicLens Architecture                      │
├──────────────┬──────────────┬──────────────┬────────────────────┤
│   Access DB  │  Flask API   │  Power BI    │   Power Apps       │
│   (.accdb)   │  (REST API)  │  (.pbit)     │   (Canvas App)     │
├──────────────┴──────────────┴──────────────┴────────────────────┤
│                                                                 │
│  Access Forms ──────► Flask API ──────► SQLite / Librosa        │
│  (frm_Main, etc.)    (port 5000)       (audio analysis)         │
│                            │                                    │
│  Power BI ──────────────────┤                                   │
│  (SonicLens.pbit)          │                                    │
│                             │                                   │
│  Power Apps ───────────────►│ (via Custom Connector)            │
│  (Canvas App)               │                                   │
│                             │                                   │
│  Power Automate ───────────►│ (scheduled flows)                 │
│  (Nightly Analysis)         │                                   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

*Generated by SonicLens Backend — BCIS 6395 Project*
"""


# ---------------------------------------------------------------------------
# 3. Main
# ---------------------------------------------------------------------------

def main():
    os.makedirs(str(DB_DIR), exist_ok=True)

    print("=" * 60)
    print("  SonicLens - Power Apps Connector Builder")
    print("=" * 60)

    # Write OpenAPI connector spec
    spec = build_connector_spec()
    with open(CONNECTOR_PATH, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=2)
    size_kb = os.path.getsize(CONNECTOR_PATH) // 1024
    print(f"[OK] Connector spec  : {CONNECTOR_PATH} ({size_kb} KB)")

    # Write setup guide
    with open(GUIDE_PATH, "w", encoding="utf-8") as f:
        f.write(SETUP_GUIDE)
    lines = SETUP_GUIDE.count("\n")
    print(f"[OK] Setup guide     : {GUIDE_PATH} ({lines} lines)")

    print(f"\n{'='*60}")
    print(f"  Files created:")
    print(f"  - SonicLens_Connector.json  (upload to Power Apps)")
    print(f"  - PowerApps_Setup_Guide.md  (step-by-step instructions)")
    print(f"\n  API Operations in connector ({len(spec['paths'])} endpoints):")
    for path, methods in spec["paths"].items():
        for method, op in methods.items():
            print(f"    [{method.upper()}] {path}")
    print(f"\n  Next steps:")
    print(f"    1. Go to https://make.powerapps.com")
    print(f"    2. Data -> Custom Connectors -> Import OpenAPI file")
    print(f"    3. Upload: {CONNECTOR_PATH}")
    print(f"    4. Follow: {GUIDE_PATH}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
