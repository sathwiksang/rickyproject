# SonicLens — Musical Feature Analysis Platform

> A full-stack, data-driven music analysis application that extracts audio features, profiles musical styles, and delivers comparative analytics through an integrated interactive dashboard.

**Academic Project** | BCIS 6395 Software Development

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [System Requirements](#system-requirements)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
  - [1. Python 3.11](#1-python-311)
  - [2. Node.js 20 LTS](#2-nodejs-20-lts)
  - [3. Git](#3-git)
  - [4. FFmpeg (for MP3 support)](#4-ffmpeg-for-mp3-support)
- [Installation](#installation)
  - [Step 1 — Clone the Repository](#step-1--clone-the-repository)
  - [Step 2 — Backend Setup](#step-2--backend-setup)
  - [Step 3 — Environment Configuration](#step-3--environment-configuration)
  - [Step 4 — Database Initialization](#step-4--database-initialization)
  - [Step 5 — Frontend Setup](#step-5--frontend-setup)
- [Running the Application](#running-the-application)
  - [Start the Backend Server](#start-the-backend-server)
  - [Start the Frontend Dev Server](#start-the-frontend-dev-server)
- [Quick Start Script](#quick-start-script)
- [Dependency Reference](#dependency-reference)
  - [Python Dependencies](#python-dependencies)
  - [Node.js Dependencies](#nodejs-dependencies)
- [API Endpoints](#api-endpoints)
- [Environment Variables](#environment-variables)
- [Running Tests](#running-tests)
- [Troubleshooting](#troubleshooting)

---

## Overview

SonicLens is a full-stack music intelligence platform that combines digital signal processing with visual analytics. It enables users to:

- **Upload audio files** (.mp3, .wav, .flac, .ogg, .m4a, .aac) and extract deep acoustic features
- **Browse and manage tracks**, artists, and genres through a searchable interface
- **Visualize audio features** — tempo, key, mode, loudness, brightness, energy, spectral centroid, MFCC coefficients, and more
- **Compare tracks and artists** using Euclidean distance and cosine similarity metrics
- **Search and import tracks** from the Spotify and iTunes APIs
- **Explore a dashboard** with aggregate statistics, feature distributions, and temporal trends
- **Export data** to Microsoft Access, Power BI, and Power Apps

---

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                        │
│  React 19 + Vite  ·  Power BI Dashboards  ·  Power Apps     │
└────────────────────────────┬─────────────────────────────────┘
                             │ REST API (JSON) — port 3000 → proxy → 5000
┌────────────────────────────▼─────────────────────────────────┐
│                    APPLICATION LAYER                          │
│  Flask 3.1  ·  Blueprints  ·  Marshmallow Validation         │
└────────────────────────────┬─────────────────────────────────┘
                             │ SQLAlchemy ORM
┌────────────────────────────▼─────────────────────────────────┐
│                    DATA LAYER                                 │
│  SQLite (dev)  ·  Microsoft Access (prod)  ·  Schema SQL     │
└────────────────────────────┬─────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────┐
│                    PROCESSING LAYER                           │
│  Librosa  ·  NumPy  ·  SciPy  ·  Feature Extraction Engine  │
└──────────────────────────────────────────────────────────────┘
```

---

## System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| Operating System | Windows 10 / macOS 12 / Ubuntu 20.04 | Windows 11 / macOS 14 / Ubuntu 22.04 |
| RAM | 4 GB | 8 GB |
| Python | 3.10 | 3.11 |
| Node.js | 18.x | 20.x LTS |
| Disk Space | 500 MB | 1 GB |
| Internet Connection | Required (Spotify / iTunes API calls) | Required |

---

## Technology Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| Backend Framework | Flask | 3.1.0 |
| ORM | SQLAlchemy / Flask-SQLAlchemy | 2.0.36 / 3.1.1 |
| Audio Processing | Librosa | 0.10.2 |
| Numerical Computing | NumPy | 1.26.4 |
| Scientific Computing | SciPy | 1.14.1 |
| Audio I/O | Soundfile | 0.12.1 |
| Data Analysis | Pandas | 2.2.3 |
| Schema Validation | Marshmallow | 3.23.2 |
| HTTP Client | Requests | 2.32.3 |
| Environment Config | Python-dotenv | 1.0.1 |
| Cross-Origin Headers | Flask-CORS | 5.0.1 |
| Frontend Framework | React | 19.2.0 |
| Build Tool | Vite | 7.3.1 |
| Charting Library | Recharts | 3.8.0 |
| Icon Library | Lucide-react | 0.577.0 |
| Database | SQLite (dev) / MS Access (prod) | — |
| Testing | Pytest + pytest-cov | 8.3.4 / 6.0.0 |
| Python Linter | Ruff | 0.8.6 |
| JS Linter | ESLint | 9.39.1 |
| Type Checker | MyPy | 1.14.1 |

---

## Project Structure

```
musical-feature-analysis/
├── README.md                          # This file
├── requirements.txt                   # Python dependencies (pinned versions)
├── config.py                          # Flask environment configuration classes
├── .env                               # Environment variables (API keys, secrets)
│
├── backend/                           # Python / Flask API layer
│   ├── __init__.py
│   ├── app.py                         # Application factory — Flask entry point
│   ├── models.py                      # SQLAlchemy ORM models (9 tables)
│   ├── database.py                    # Database engine & session management
│   ├── audio_processor.py             # Librosa feature extraction engine
│   ├── seed.py                        # Sample data seeding script
│   ├── create_access_db.py            # Microsoft Access database setup
│   ├── create_powerbi_template.py     # Power BI template generator
│   ├── create_powerapps_connector.py  # Power Apps connector generator
│   │
│   ├── api/                           # Flask Blueprints (REST endpoints)
│   │   ├── __init__.py
│   │   ├── tracks.py                  # Track CRUD + feature analysis
│   │   ├── artists.py                 # Artist profile endpoints
│   │   ├── genres.py                  # Genre profile endpoints
│   │   ├── comparison.py              # Comparative analysis endpoints
│   │   ├── dashboard.py               # Aggregated dashboard endpoints
│   │   ├── spotify.py                 # Spotify API integration
│   │   └── itunes.py                  # iTunes API integration
│   │
│   └── services/                      # Business logic layer
│       ├── __init__.py
│       ├── feature_service.py         # Feature extraction orchestration
│       ├── profile_service.py         # Artist / genre style profiling
│       ├── spotify_service.py         # Spotify API client
│       ├── itunes_service.py          # iTunes API client
│       └── enrichment.py              # External metadata enrichment
│
├── frontend/                          # React + Vite frontend
│   ├── package.json                   # Node.js dependencies & npm scripts
│   ├── vite.config.js                 # Vite config (dev proxy → Flask on port 5000)
│   ├── index.html                     # HTML shell / entry point
│   ├── eslint.config.js               # ESLint rules
│   ├── src/
│   │   ├── main.jsx                   # React DOM entry point
│   │   ├── App.jsx                    # Root React component
│   │   ├── SonicLensApp.jsx           # Main application (UI + API calls)
│   │   ├── App.css                    # Component-level styles
│   │   └── index.css                  # Global styles
│   └── public/                        # Static assets
│
├── database/                          # Database files & schema
│   ├── schema.sql                     # ANSI SQL schema (SQLite + Access compatible)
│   ├── soniclens_dev.db               # SQLite development database (auto-created)
│   ├── SonicLens.accdb                # Microsoft Access database
│   ├── SonicLens.pbit                 # Power BI template file
│   ├── SonicLens_Connector.json       # Power Apps connector definition
│   └── PowerApps_Setup_Guide.md       # Power Apps integration guide
│
├── tests/                             # Pytest test suite
│   ├── conftest.py                    # Shared pytest fixtures
│   ├── test_audio_processor.py        # Audio processing unit tests
│   ├── test_feature_service.py        # Feature service tests
│   └── test_api.py                    # API endpoint integration tests
│
├── uploads/                           # User-uploaded audio files (auto-created)
│   └── audio/
│
└── docs/                              # Additional documentation
    └── powerbi_connection.md          # Power BI ODBC/REST connection guide
```

---

## Prerequisites

Install the following software before proceeding. All installation steps are provided for Windows, macOS, and Linux.

---

### 1. Python 3.11

SonicLens requires Python 3.10 or higher. Python 3.11 is recommended.

**Check if already installed:**
```bash
python --version
# or
python3 --version
```

**Windows:**
1. Visit [https://www.python.org/downloads/](https://www.python.org/downloads/) and download the Python 3.11 installer.
2. Run the installer. **Critical:** Check **"Add Python to PATH"** before clicking Install.
3. Verify:
   ```bash
   python --version
   # Expected: Python 3.11.x

   pip --version
   # Expected: pip 23.x or higher
   ```

**macOS (via Homebrew):**
```bash
# Install Homebrew if not present
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install Python 3.11
brew install python@3.11

# Verify
python3.11 --version
```

**Ubuntu / Debian:**
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3.11-pip -y
python3.11 --version
```

---

### 2. Node.js 20 LTS

The React frontend requires Node.js 18 or higher. Node.js 20 LTS is recommended.

**Check if already installed:**
```bash
node --version
npm --version
```

**All platforms — using nvm (recommended):**

*Windows* — Download and install [nvm-windows](https://github.com/coreybutler/nvm-windows/releases) (choose `nvm-setup.exe`), then:
```bash
nvm install 20
nvm use 20
```

*macOS / Linux:*
```bash
# Install nvm
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash

# Reload shell configuration
source ~/.bashrc    # or ~/.zshrc on macOS

# Install Node.js 20 LTS
nvm install 20
nvm use 20

# Verify
node --version    # Expected: v20.x.x
npm --version     # Expected: 10.x.x
```

**Direct installer (all platforms):**
Download the LTS installer from [https://nodejs.org/en/download](https://nodejs.org/en/download) and run it.

---

### 3. Git

Required to clone the repository.

**Check if already installed:**
```bash
git --version
```

**Windows:** Download and install from [https://git-scm.com/download/win](https://git-scm.com/download/win)

**macOS:**
```bash
brew install git
```

**Ubuntu / Debian:**
```bash
sudo apt install git -y
```

---

### 4. FFmpeg (for MP3 support)

Librosa requires FFmpeg to decode MP3, M4A, and AAC audio files. WAV and FLAC work without it.

**Windows (via Chocolatey):**
```bash
# Install Chocolatey first if not present: https://chocolatey.org/install
choco install ffmpeg
```

**Windows (manual):** Download from [https://ffmpeg.org/download.html](https://ffmpeg.org/download.html), extract, and add the `bin/` folder to your system PATH.

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu / Debian:**
```bash
sudo apt install ffmpeg -y
```

**Verify:**
```bash
ffmpeg -version
```

---

## Installation

### Step 1 — Clone the Repository

```bash
# SSH (requires SSH key added to GitHub account)
git clone git@github.com:sathwiksang/rickyproject.git
cd rickyproject

# HTTPS (alternative — no SSH key required)
git clone https://github.com/sathwiksang/rickyproject.git
cd rickyproject
```

---

### Step 2 — Backend Setup

A Python virtual environment isolates project dependencies from your system Python installation. This step is mandatory.

```bash
# Create a virtual environment named "venv"
python -m venv venv

# Activate the virtual environment
# Windows — Command Prompt:
venv\Scripts\activate.bat

# Windows — PowerShell:
venv\Scripts\Activate.ps1

# macOS / Linux:
source venv/bin/activate
```

After activation, your terminal prompt will show `(venv)`. Now install all Python dependencies:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

> Installation includes Librosa and its scientific computing dependencies (NumPy, SciPy). This may take **3–5 minutes** on first run.

---

### Step 3 — Environment Configuration

The application reads secrets and API credentials from a `.env` file in the project root.

```bash
# Copy the example template
cp .env.example .env    # macOS / Linux
copy .env.example .env  # Windows CMD
```

Open `.env` in any text editor and configure the values:

```env
# Flask Application
FLASK_ENV=development
SECRET_KEY=replace-this-with-a-long-random-string

# Spotify Web API Credentials
# Obtain free credentials at: https://developer.spotify.com/dashboard
SPOTIFY_CLIENT_ID=your_spotify_client_id_here
SPOTIFY_CLIENT_SECRET=your_spotify_client_secret_here

# Database (leave unchanged for SQLite development)
DATABASE_URL=sqlite:///database/soniclens_dev.db
```

**How to obtain free Spotify API credentials:**
1. Visit [https://developer.spotify.com/dashboard](https://developer.spotify.com/dashboard)
2. Log in with a Spotify account (free account is sufficient)
3. Click **Create app**, fill in a name and description
4. Copy the **Client ID** and **Client Secret** into `.env`

> The application runs without Spotify credentials — only the Spotify Search and Import features will be disabled.

---

### Step 4 — Database Initialization

Initialize the SQLite database and optionally seed it with sample data:

```bash
# Ensure the virtual environment is active (prompt shows (venv))

# Initialize the database schema
python -c "from backend.database import init_db; init_db()"

# (Optional but recommended) Seed with sample artists, albums, and tracks
python backend/seed.py
```

The database will be created at `database/soniclens_dev.db`.

---

### Step 5 — Frontend Setup

```bash
# Navigate into the frontend directory
cd frontend

# Install all Node.js dependencies
npm install

# Return to the project root
cd ..
```

This installs React, Vite, Recharts, Lucide-react, and all development tooling defined in `frontend/package.json`. The `node_modules/` directory will be created automatically.

---

## Running the Application

The application runs as two independent servers that communicate via HTTP. Both must be running simultaneously.

| Server | Technology | URL |
|--------|-----------|-----|
| Backend REST API | Flask (Python) | http://localhost:5000 |
| Frontend UI | Vite (React) | http://localhost:3000 |

Open **two separate terminal windows**. Activate the virtual environment in Terminal 1.

---

### Start the Backend Server

**Terminal 1 — from the project root:**

```bash
# Activate virtual environment
source venv/bin/activate        # macOS / Linux
venv\Scripts\activate.bat       # Windows CMD
venv\Scripts\Activate.ps1       # Windows PowerShell

# Start the Flask API server
python backend/app.py
```

Expected output:
```
 * Running on http://0.0.0.0:5000
 * Debug mode: on
 * Restarting with stat
 * Debugger is active!
```

Verify the backend is healthy:
```bash
curl http://localhost:5000/health
# Expected: {"status": "healthy", ...}
```

---

### Start the Frontend Dev Server

**Terminal 2 — from the project root:**

```bash
cd frontend
npm run dev
```

Expected output:
```
  VITE v7.3.1  ready in 312 ms

  ➜  Local:   http://localhost:3000/
  ➜  Network: use --host to expose
```

Open your browser and navigate to **[http://localhost:3000](http://localhost:3000)**.

The Vite dev server is pre-configured to proxy all `/api` and `/health` requests to `http://localhost:5000`, so both servers must be running at the same time.

---

## Quick Start Script

After completing the full installation above, use these scripts for subsequent runs.

**macOS / Linux — save as `start.sh` and run with `bash start.sh`:**

```bash
#!/bin/bash
set -e

echo "Starting SonicLens Backend..."
source venv/bin/activate
python backend/app.py &
BACKEND_PID=$!

echo "Starting SonicLens Frontend..."
cd frontend
npm run dev &
FRONTEND_PID=$!

echo ""
echo "SonicLens is running!"
echo "  Backend API : http://localhost:5000"
echo "  Frontend UI : http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop all servers."

trap "kill $BACKEND_PID $FRONTEND_PID" EXIT
wait
```

**Windows — save as `start.bat` and double-click:**

```bat
@echo off
echo Starting SonicLens...
start "SonicLens Backend" cmd /k "venv\Scripts\activate.bat && python backend\app.py"
start "SonicLens Frontend" cmd /k "cd frontend && npm run dev"
echo.
echo Backend API:  http://localhost:5000
echo Frontend UI:  http://localhost:3000
echo.
echo Two terminal windows have been opened. Close them to stop the servers.
```

---

## Dependency Reference

### Python Dependencies

All packages below are installed by running `pip install -r requirements.txt`.

---

#### Core Web Framework

| Package | Version | Purpose |
|---------|---------|---------|
| **flask** | 3.1.0 | Lightweight WSGI web micro-framework that powers the REST API server. Handles HTTP routing, request/response lifecycle, and application configuration |
| **flask-cors** | 5.0.1 | Flask extension that injects Cross-Origin Resource Sharing (CORS) headers into responses. Required because the React dev server runs on port 3000 and the Flask API runs on port 5000 — browsers block cross-origin requests without CORS headers |
| **flask-sqlalchemy** | 3.1.1 | Flask integration layer for SQLAlchemy. Provides the `db` application object with automatic session scoping per HTTP request, eliminating manual connection management |

---

#### Database

| Package | Version | Purpose |
|---------|---------|---------|
| **sqlalchemy** | 2.0.36 | Python ORM (Object-Relational Mapper). Defines database tables as Python classes (`Model`), enabling type-safe queries, relationships, and migrations without writing raw SQL. The `2.x` series uses an improved "2.0-style" query API |

---

#### Audio Processing

| Package | Version | Purpose |
|---------|---------|---------|
| **librosa** | 0.10.2.post1 | Core audio analysis library. Loads audio files and extracts acoustic features: tempo, beat tracking, spectral centroid, bandwidth, rolloff, zero-crossing rate, chroma vectors, MFCC (Mel-frequency cepstral coefficients), and RMS energy. All feature extraction logic in `audio_processor.py` depends on this library |
| **numpy** | 1.26.4 | Fundamental N-dimensional array library for Python. Librosa, SciPy, and Pandas all operate on NumPy arrays internally. Required for vectorized math operations, FFT computation, and array manipulation throughout the signal processing pipeline |
| **scipy** | 1.14.1 | Scientific computing library providing advanced signal processing functions: FFT (Fast Fourier Transform), digital filters, statistical distributions, and interpolation. Librosa uses SciPy internally for spectral analysis |
| **soundfile** | 0.12.1 | Audio file reader and writer using the libsndfile C library. Reads WAV, FLAC, OGG, and AIFF formats. Librosa uses Soundfile as its default audio decoder for uncompressed formats |

> **Note on MP3 support:** Soundfile cannot decode MP3 files. FFmpeg (a system-level dependency) must be installed separately for MP3, M4A, and AAC support. See [Prerequisites — FFmpeg](#4-ffmpeg-for-mp3-support).

---

#### Data Handling

| Package | Version | Purpose |
|---------|---------|---------|
| **pandas** | 2.2.3 | DataFrame-based data manipulation library. Used to aggregate extracted feature vectors across multiple tracks, compute descriptive statistics (mean, std, min, max), and prepare structured data for API responses and Power BI export |

---

#### API Utilities

| Package | Version | Purpose |
|---------|---------|---------|
| **marshmallow** | 3.23.2 | Serialization and deserialization library. Validates incoming JSON request bodies against schemas, converts SQLAlchemy model instances to JSON-serializable dictionaries, and handles nested relationships cleanly |
| **python-dotenv** | 1.0.1 | Reads key-value pairs from the `.env` file and loads them into `os.environ` at application startup. Keeps secrets (API keys, database URLs) out of source code |
| **requests** | 2.32.3 | HTTP client library for making outbound API calls. Used by `spotify_service.py` to call the Spotify Web API and by `itunes_service.py` to call the iTunes Search API |

---

#### Testing

| Package | Version | Purpose |
|---------|---------|---------|
| **pytest** | 8.3.4 | Python testing framework. Discovers and runs test files in the `tests/` directory. Supports fixtures, parametrize decorators, and assertion rewriting for readable failure messages |
| **pytest-cov** | 6.0.0 | Pytest plugin that measures code coverage during test runs. Generates HTML, terminal, and XML reports showing which lines of code are exercised by tests |

---

#### Code Quality

| Package | Version | Purpose |
|---------|---------|---------|
| **ruff** | 0.8.6 | Extremely fast Python linter and formatter written in Rust. Enforces PEP 8 style rules, detects unused imports, and catches common Python anti-patterns. Replaces Flake8, isort, and pycodestyle in a single tool |
| **mypy** | 1.14.1 | Static type checker for Python. Verifies that type annotations are correct and consistent across the codebase without executing the code. Catches type mismatches at development time rather than runtime |

---

### Node.js Dependencies

All packages below are installed by running `npm install` inside the `frontend/` directory.

---

#### Production Dependencies

These packages are bundled into the browser-facing JavaScript output.

| Package | Version | Purpose |
|---------|---------|---------|
| **react** | ^19.2.0 | Core React library. Provides the component model, the virtual DOM, and hooks (`useState`, `useEffect`, `useCallback`, `useMemo`) used throughout `SonicLensApp.jsx` to manage state and side effects |
| **react-dom** | ^19.2.0 | React's DOM renderer. Bridges React's virtual DOM to the real browser DOM. The `ReactDOM.createRoot()` call in `main.jsx` requires this package. Must always be used alongside `react` |
| **recharts** | ^3.8.0 | Composable charting library built on React and D3. Used throughout SonicLens to render: bar charts (feature comparison), radar charts (style profiles), line charts (trends), pie charts (genre distribution), scatter plots (feature clustering), and area charts (distributions) |
| **lucide-react** | ^0.577.0 | React component library providing over 1,000 clean, consistent SVG icons. Used for all UI icons in SonicLens: music notes, search, upload, play, navigation arrows, settings, and more |

---

#### Development Dependencies

These packages are used only during development and build steps — they are not shipped to the browser.

| Package | Version | Purpose |
|---------|---------|---------|
| **vite** | ^7.3.1 | Next-generation frontend build tool. Provides near-instant dev server startup via native ES module imports and lightning-fast Hot Module Replacement (HMR). Also bundles the production build via Rollup |
| **@vitejs/plugin-react** | ^5.1.1 | Official Vite plugin for React support. Enables JSX transformation and React Fast Refresh, which updates React components in the browser without a full page reload during development |
| **eslint** | ^9.39.1 | JavaScript and JSX static analysis tool. Parses source files and reports code quality issues, potential bugs, and style violations according to configured rules |
| **eslint-plugin-react-hooks** | ^7.0.1 | ESLint plugin that enforces the Rules of Hooks — prevents illegal hook usage such as calling hooks inside conditions, loops, or nested functions |
| **eslint-plugin-react-refresh** | ^0.4.24 | ESLint plugin that ensures React components are structured compatibly with Vite's Fast Refresh hot reload mechanism |
| **@eslint/js** | ^9.39.1 | ESLint's official JavaScript recommended rule set — provides the baseline configuration for standard JavaScript best practices |
| **globals** | ^16.5.0 | Provides lists of known global variable names (browser globals like `window`, `document`; Node.js globals like `process`, `__dirname`) for ESLint's environment awareness |
| **@types/react** | ^19.2.7 | TypeScript type definitions for React. Enables accurate IntelliSense and autocompletion in editors (VS Code, WebStorm) even without a full TypeScript setup |
| **@types/react-dom** | ^19.2.3 | TypeScript type definitions for `react-dom`. Complements `@types/react` for DOM-specific APIs |

---

## API Endpoints

The Flask backend exposes the following REST API at `http://localhost:5000`:

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Server health check |
| GET | `/api/v1/tracks` | List tracks (supports `?page=`, `?artist=`, `?genre=`, `?analyzed=` filters) |
| POST | `/api/v1/tracks` | Create a new track record |
| GET | `/api/v1/tracks/:id` | Retrieve a track with its extracted features |
| DELETE | `/api/v1/tracks/:id` | Delete a track record |
| POST | `/api/v1/tracks/:id/analyze` | Trigger audio feature extraction for a track |
| GET | `/api/v1/artists` | List all artists |
| GET | `/api/v1/artists/:id/profile` | Aggregated style profile for an artist |
| GET | `/api/v1/genres` | List all genres |
| GET | `/api/v1/genres/:id/profile` | Feature distribution for a genre |
| POST | `/api/v1/compare/tracks` | Compare two or more tracks side-by-side |
| POST | `/api/v1/compare/artists` | Compare artist style profiles |
| GET | `/api/v1/dashboard/overview` | Aggregate statistics (counts, averages) |
| GET | `/api/v1/dashboard/distributions` | Feature distribution histograms |
| GET | `/api/v1/dashboard/trends` | Temporal trend data |
| GET | `/api/v1/spotify/status` | Check Spotify API configuration |
| GET | `/api/v1/spotify/search?q=` | Search tracks on Spotify |
| POST | `/api/v1/spotify/import` | Import a Spotify track into the database |
| GET | `/api/v1/itunes/search?q=` | Search tracks on iTunes |

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `FLASK_ENV` | No | `development` | Flask environment mode (`development`, `testing`, `production`) |
| `SECRET_KEY` | Yes (production) | `dev-secret-change-in-production` | Flask session signing secret — use a long random string in production |
| `SPOTIFY_CLIENT_ID` | No | — | Spotify Developer API Client ID |
| `SPOTIFY_CLIENT_SECRET` | No | — | Spotify Developer API Client Secret |
| `DATABASE_URL` | No | `sqlite:///database/soniclens_dev.db` | Full SQLAlchemy database connection URL |

---

## Running Tests

```bash
# Activate virtual environment
source venv/bin/activate    # macOS / Linux
venv\Scripts\activate.bat   # Windows CMD

# Run the full test suite
pytest tests/

# Run with terminal coverage report
pytest --cov=backend tests/

# Run with detailed HTML coverage report
pytest --cov=backend tests/ --cov-report=html

# Open the HTML report
open htmlcov/index.html      # macOS
start htmlcov\index.html     # Windows
xdg-open htmlcov/index.html  # Linux
```

---

## Troubleshooting

### `ModuleNotFoundError: No module named 'librosa'` (or any other module)

The virtual environment is not activated, or `pip install -r requirements.txt` was not run.

```bash
source venv/bin/activate           # macOS / Linux
venv\Scripts\activate.bat          # Windows CMD
pip install -r requirements.txt
```

---

### `CORS error` in the browser console

Ensure the Flask backend is running on port 5000 **before** starting the Vite frontend. The Vite dev server proxies `/api` calls to `http://localhost:5000` — if the backend is not running, all API calls will fail.

---

### `npm run dev` fails with `vite: command not found`

The `node_modules/` directory is missing. Re-run the installation step:

```bash
cd frontend
npm install
npm run dev
```

---

### Spotify search returns `401 Unauthorized` or `503` errors

Verify your `.env` file contains valid `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET` values with no extra spaces or quotes. Test the status endpoint:

```bash
curl http://localhost:5000/api/v1/spotify/status
```

---

### `database is locked` error (SQLite)

Multiple Flask processes are running simultaneously, causing SQLite contention. Stop all running Flask instances and delete the WAL files:

```bash
# Stop all Flask processes, then:
rm database/soniclens_dev.db-shm database/soniclens_dev.db-wal    # macOS/Linux
del database\soniclens_dev.db-shm database\soniclens_dev.db-wal   # Windows
```

---

### `Port 5000 is already in use`

```bash
# macOS / Linux — find and kill the process
lsof -ti:5000 | xargs kill -9

# Windows — find and kill the process
netstat -ano | findstr :5000
taskkill /PID <PID_NUMBER> /F
```

---

### MP3 files fail to analyze

FFmpeg is not installed or not on the system PATH. See [Prerequisites — FFmpeg](#4-ffmpeg-for-mp3-support) for installation instructions.

---

### `PowerShell: cannot be loaded because running scripts is disabled`

Run this command in PowerShell as Administrator to allow script execution:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## License

Academic project — BCIS 6395 Software Development. All rights reserved by the project authors.
