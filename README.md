# Massachusetts Live Flight Tracker (MAFlightTracker)

[![CI/CD Pipeline](https://github.com/Cappuccino-san/MAFlightTracker/actions/workflows/ci.yml/badge.svg)](https://github.com/Cappuccino-san/MAFlightTracker/actions/workflows/ci.yml)
[![GitHub Pages](https://github.com/Cappuccino-san/MAFlightTracker/actions/workflows/pages.yml/badge.svg)](https://cappuccino-san.github.io/MAFlightTracker/)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Node.js 22+](https://img.shields.io/badge/node-22+-339933.svg?logo=nodedotjs&logoColor=white)](https://nodejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB.svg?logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-8-646CFF.svg?logo=vite&logoColor=white)](https://vite.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg?logo=docker&logoColor=white)](docker-compose.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**MAFlightTracker** is a real-time, 60fps airspace radar web application tracking live ADS-B traffic across Massachusetts and its 29 public-use regional airports (including Boston Logan `KBOS`, Hanscom `KBED`, Worcester `KORH`, Nantucket `KACK`, and Martha's Vineyard `KMVY`).

> **Live Radar Demo (GitHub Pages):** [https://cappuccino-san.github.io/MAFlightTracker/](https://cappuccino-san.github.io/MAFlightTracker/) *(Static Demo Mode with 60fps dead-reckoning over Massachusetts; run locally or via Docker Compose for live ADS-B WebSocket streaming)*

---

## Quickstart

### 1. Bootstrap Environment Configuration

```bash
git clone https://github.com/Cappuccino-san/MAFlightTracker.git
cd MAFlightTracker

# Copy the safe placeholder template (anonymous mode works out of the box)
cp .env.example .env
```

### 2. Run Locally (Backend + Frontend)

**Start the FastAPI WebSocket Backend:**

```bash
pip install -r backend/requirements-dev.txt
cd backend
python -m uvicorn main:app --reload --port 8000
```

**Start the React + Vite Frontend (new terminal):**

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173` in your browser. Verify backend health at `http://localhost:8000/health`.

### 3. Run Offline Verification Suites

All backend and frontend tests run 100% offline with zero live credentials or external network calls:

```bash
# Backend lint & unit/WebSocket smoke tests
ruff check backend
pytest -v backend/tests

# Frontend lint, unit tests, and production bundle build
cd frontend
npm run lint
npm test
npm run build
```

---

## Docker Quickstart

Launch the non-root FastAPI backend and unprivileged Nginx frontend (with automatic WebSocket `/ws` and `/health` reverse-proxying) in an isolated Docker Compose network:

```bash
# Copy environment template (optional: configure OpenSky credentials inside .env)
cp .env.example .env

# Build and launch both services
docker compose up --build -d

# Verify backend and proxied frontend health endpoints (HTTP 200)
curl -fsS http://localhost:8000/health
curl -fsS http://localhost:5173/health

# Access the live radar UI
# Web UI: http://localhost:5173
# WebSocket Stream: ws://localhost:5173/ws (proxied to backend:8000/ws)
```

> **Environment Injection Note:** `docker-compose.yml` reads variables from a root `.env` file automatically when present, and falls back safely to anonymous mode defaults when `.env` is absent. Never commit `.env` to version control; `.dockerignore` strictly excludes `.env*`, `.git`, `.venv`, and `node_modules` from build contexts.

Tear down containers and networks cleanly with:

```bash
docker compose down -v
```

---

## System Architecture

- **Telemetry Ingestion & WebSocket Hub (`backend/`)**: Asynchronous FastAPI service that polls the Massachusetts ADS-B feed (`ADSB.lol` 100 NM radius around `42.36, -71.05`) only when at least one WebSocket client is connected, normalizes imperial/aviation units (ft, knots, ft/min) into SI metrics, maintains a bounded 15-point position trail per ICAO hex with stale-aircraft pruning, and broadcasts JSON frames to connected clients.
- **Configuration & Fail-Fast Guard (`backend/config.py`)**: Pydantic `BaseSettings` loader that defaults cleanly to anonymous mode when `OPENSKY_USERNAME`/`OPENSKY_PASSWORD` are unset or blank, while failing fast on partial credential pairs, out-of-range poll intervals, or malformed URLs.
- **60fps Dead-Reckoning Radar UI (`frontend/`)**: React 19 + Tailwind CSS v4 + React-Leaflet dashboard featuring glassmorphism flight categorization (`Taking Off`, `Landing`, `In Air`, `Landed`), interactive search, 29 toggleable Massachusetts airports, new-aircraft toast alerts, and an optional static `VITE_DEMO_MODE` for GitHub Pages.

```mermaid
%%{init: {'flowchart': {'htmlLabels': false}}}%%
graph TD
    subgraph External["External Aviation Data Sources"]
        ADSB["ADSB.lol Feed (100 NM BOS)"]
        HexDB["HexDB Aircraft Metadata API"]
        OpenSky["OpenSky Routes API (Optional Auth)"]
    end

    subgraph Backend["Backend Tier (FastAPI + Uvicorn :8000)"]
        Config["Pydantic BaseSettings (config.py)"]
        Poller["Async Poller & Parser (parse_states)"]
        Trails["Bounded 15-Point Trail Cache"]
        WSHub["ConnectionManager (/ws & /health)"]

        Config --> Poller
        Poller --> Trails
        Trails --> WSHub
    end

    subgraph Edge["Container Edge / Reverse Proxy"]
        Nginx["Unprivileged Nginx (:8080 -> :5173)"]
    end

    subgraph Frontend["Frontend Tier (React 19 + Vite + Leaflet)"]
        App["App.jsx (Categorization & Search)"]
        Utils["flightUtils.js (Dead-Reckoning Math)"]
        Map["FlightMap.jsx (60fps rAF Marker Loop)"]
        Flasher["FlightFlasher.jsx (Arrival Alerts)"]

        App --> Map
        App --> Flasher
        Utils --> App
        Utils --> Map
    end

    ADSB -->|10s JSON Poll| Poller
    HexDB -.->|ICAO Lookup| Poller
    OpenSky -.->|Route Lookup| Poller
    WSHub <-->|JSON WebSocket /ws| Nginx
    Nginx <-->|HTTP & WS Upgrade| App
```

---

## Environment Variables & Configuration

Copy `.env.example` to `.env` to customize runtime behavior. Blank optional credentials automatically select anonymous mode.

| Variable | Scope | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `OPENSKY_USERNAME` | Backend | Optional* | *(empty — anonymous)* | OpenSky Network username for authenticated route lookups. |
| `OPENSKY_PASSWORD` | Backend | Optional* | *(empty — anonymous)* | OpenSky Network password paired with `OPENSKY_USERNAME`. |
| `ADSB_API_URL` | Backend | No | `https://api.adsb.lol/v2/point/42.36/-71.05/100` | Upstream ADS-B JSON endpoint centered on Boston/Massachusetts. |
| `POLL_INTERVAL` | Backend | No | `10` | Telemetry polling cadence in seconds (validated range: `1`–`300`). |
| `LOG_LEVEL` | Backend | No | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`). |
| `CORS_ORIGINS` | Backend | No | `*` | Comma-separated allowed CORS origins. |
| `VITE_API_BASE_URL` | Frontend | No | `http://localhost:8000` | Backend HTTP origin (automatically converted to `ws://` / `wss://` when `VITE_WS_URL` is unset). |
| `VITE_WS_URL` | Frontend | No | `ws://localhost:8000/ws` | Explicit WebSocket telemetry endpoint override. |
| `VITE_DEMO_MODE` | Frontend | No | `false` | Set to `true` to run deterministic simulated Massachusetts traffic without a backend (used by GitHub Pages). |

*\*Invariant: `OPENSKY_USERNAME` and `OPENSKY_PASSWORD` must either both be set or both be omitted; supplying only one fails fast at startup with a Pydantic `ValidationError`.*

---

## Engineering Differentiation & Verification

1. **60fps DOM-Detached Dead-Reckoning**: Rather than forcing React reconciliation on every animation frame, `InterpolatedFlightMarker` projects each aircraft's latitude/longitude forward along its true heading (`projectPosition` in `frontend/src/utils/flightUtils.js`) via `requestAnimationFrame` directly against Leaflet's imperative marker ref (`marker.setLatLng`), keeping CPU overhead low while polling upstream ADS-B only once every 10 seconds.
2. **Demand-Driven Upstream Polling & Bounded Memory**: The background poller skips external HTTP requests completely when `manager.active_connections` is empty, caps each aircraft's trail to 15 coordinates, and prunes departed ICAO entries on every cycle so long-running containers exhibit flat memory usage.
3. **Fail-Fast Configuration & Secret Hygiene**: Startup validation (`backend/config.py`) catches malformed URLs, invalid polling intervals, and half-configured OpenSky credentials before serving traffic. CI enforces full-history `gitleaks` scanning, `ruff`, `oxlint`, offline unit/WebSocket tests, and a full `docker compose` health-check smoke test on every push and pull request.
4. **Offline Deterministic Test Matrix**:
   - **Backend (`backend/tests/test_main.py`)**: 12 Pytest cases validating `Settings` anonymous fallback & fail-fast errors, ADS-B unit conversions (barometric ft -> m, groundspeed kts -> m/s, vertical rate fpm -> m/s), trail capping/pruning, `/health`, and `/ws` lifecycle.
   - **Frontend (`frontend/src/utils/flightUtils.test.js`)**: 5 Node native test runner cases verifying flight phase categorization, search filtering, dead-reckoning projection accuracy, WebSocket URL resolution, and aviation unit formatting.

---

## Governance, Licensing & Standards

MAFlightTracker follows standardized open-source and security governance practices:

- [LICENSE](LICENSE): MIT License — Copyright (c) 2026 Cappuccino-san.
- [SECURITY.md](SECURITY.md): Supported versions, private vulnerability reporting, and response SLAs.
- [CONTRIBUTING.md](CONTRIBUTING.md): Prerequisites, offline test commands, coding standards, and PR guidelines.
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md): Contributor Covenant v2.1.
- [Issue Templates](.github/ISSUE_TEMPLATE/): Structured bug report and feature request forms.
- [Pull Request Template](.github/pull_request_template.md): Verification matrix and secret-hygiene checklist.
