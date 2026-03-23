# Power BI Integration Guide

This document describes how to connect Microsoft Power BI to the SonicLens database for creating rich visualizations and dashboards.

## Connection Options

### Option A: Direct Database Connection (SQLite)

1. Open Power BI Desktop.
2. Select **Get Data → More → ODBC**.
3. Configure an ODBC DSN for the SQLite database file located at `database/soniclens_dev.db`.
4. Import the following tables: `tracks`, `audio_features`, `spectral_features`, `artists`, `genres`, `track_genres`, `style_profiles`.
5. Power BI will detect relationships automatically from the schema.

### Option B: REST API Connection

1. Open Power BI Desktop.
2. Select **Get Data → Web**.
3. Enter the API endpoint URLs to load data as JSON tables.

Recommended endpoints for dashboard data:

| Endpoint | Purpose |
|---|---|
| `http://localhost:5000/api/v1/dashboard/overview` | KPI cards |
| `http://localhost:5000/api/v1/dashboard/distributions` | Histograms |
| `http://localhost:5000/api/v1/dashboard/trends` | Time series |
| `http://localhost:5000/api/v1/dashboard/genre-comparison` | Radar charts |
| `http://localhost:5000/api/v1/tracks?per_page=100` | Full track table |

### Option C: Microsoft Access via ODBC

1. Link the SQLite database (or direct Access `.accdb` file) tables.
2. Create pass-through or local queries in Access.
3. Connect Power BI to the Access database using the Access connector.

## Recommended Dashboard Pages

### Page 1: Collection Overview
- Card visuals for total tracks, artists, genres, average tempo.
- Donut chart for genre distribution.
- Bar chart of tracks per artist.

### Page 2: Feature Distributions
- Histogram of tempo distribution.
- Bar chart of key distribution (C through B).
- Histogram of loudness values.
- Scatter plot of energy vs. brightness.

### Page 3: Genre Comparison
- Radar chart comparing average features across genres.
- Clustered bar chart of genre averages.

### Page 4: Temporal Trends
- Line chart of average tempo by release year.
- Area chart of average loudness over time.
- Line chart of energy trends.

### Page 5: Track Comparison
- Table visual with conditional formatting on feature columns.
- Parallel coordinates chart comparing selected tracks.

## Data Refresh

Configure scheduled refresh in Power BI Service to pull updated data from the API at regular intervals, or set up a gateway for direct database refresh.
