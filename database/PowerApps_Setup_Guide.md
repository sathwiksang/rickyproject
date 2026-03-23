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
source venv/Scripts/activate       # Windows: venv\Scripts\activate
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
   C:\path\to\musical-feature-analysis\database\SonicLens.accdb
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
