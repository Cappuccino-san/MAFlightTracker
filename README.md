# Massachusetts Live Flight Tracker (MAFlightTracker)

[![CI](https://github.com/Cappuccino-san/MAFlightTracker/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Cappuccino-san/MAFlightTracker/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Cappuccino-san/MAFlightTracker)](https://github.com/Cappuccino-san/MAFlightTracker/releases)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Node.js 22+](https://img.shields.io/badge/node-22+-339933.svg?logo=nodedotjs&logoColor=white)](https://nodejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB.svg?logo=react&logoColor=black)](https://react.dev/)
[![Ruff](https://img.shields.io/badge/lint-Ruff%20%2B%20Oxlint-D7FF64.svg?logo=ruff&logoColor=black)](https://docs.astral.sh/ruff/)
[![Docker](https://img.shields.io/badge/platform-Docker%20Compose-2496ED.svg?logo=docker&logoColor=white)](docker-compose.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A real-time airspace radar for Massachusetts: an async **FastAPI** service polls the ADSB.lol feed, normalizes units, and streams aircraft state over **WebSockets** to a **React 19 + Leaflet** UI that dead-reckons every aircraft at 60fps. It covers Boston Logan (`KBOS`) and 28 other public-use airports, polls upstream only while clients are connected, keeps memory bounded, and validates its configuration at startup so bad settings fail immediately.

> **Live demo (GitHub Pages):** https://cappuccino-san.github.io/MAFlightTracker/ — static demo mode with simulated traffic. Run locally or with Docker for live ADS-B data.

---

## Key Systems / Features

- **Demand-driven telemetry hub**: the async poller skips upstream HTTP calls when no WebSocket clients are connected and broadcasts normalized JSON frames (ft→m, kts→m/s, fpm→m/s) to every connected client.
- **Bounded state**: each ICAO hex keeps a trail of at most 15 points, and aircraft that leave the feed are pruned every cycle, so memory stays flat on long runs.
- **60fps dead-reckoning**: `requestAnimationFrame` moves Leaflet markers imperatively, projecting each aircraft along its heading without a React re-render per frame.
- **Fail-fast config**: Pydantic `BaseSettings` rejects partial OpenSky credentials, out-of-range poll intervals, and malformed URLs.
- **Flight phase classification**: aircraft are tagged Taking Off / Landing / In Air / Landed; the UI also offers search, 29 toggleable airports, and alerts for newly seen aircraft.
- **Hardened delivery**: non-root backend and unprivileged Nginx containers, `/ws` and `/health` reverse-proxied, a full-history Gitleaks scan in CI, and Dependabot across 4 ecosystems.

## Quick Start / Installation

```bash
git clone https://github.com/Cappuccino-san/MAFlightTracker.git
cd MAFlightTracker
cp .env.example .env            # anonymous mode works out of the box

# Option A — Docker (recommended)
docker compose up --build -d
curl -fsS http://localhost:5173/health   # UI at http://localhost:5173

# Option B — local dev
pip install -r backend/requirements-dev.txt
(cd backend && python -m uvicorn main:app --reload --port 8000) &
cd frontend && npm ci && npm run dev     # http://localhost:5173
```

Tear down with `docker compose down -v`.

## Verification / Testing

```bash
# Backend: format, lint, tests (12 offline pytest cases)
ruff format --check backend && ruff check backend
pytest -v backend/tests

# Frontend: lint, tests (5 node:test cases), production build
cd frontend && npm run lint && npm test && npm run build
```

None of the tests call live external APIs. On every push to `main` and every pull request, [`ci.yml`](.github/workflows/ci.yml) runs:

| Job | Checks |
| :--- | :--- |
| Secret Scan | Gitleaks over full git history |
| Backend (Py 3.11 / 3.12) | `ruff format --check`, `ruff check`, `pytest` |
| Frontend | `oxlint`, `node --test`, `vite build` |
| Docker Smoke | `docker compose build`, then health checks on the backend and the proxied frontend |

---

## Latest Release Highlights

**v0.1.0**: first tagged release of the full stack.

- ADSB.lol live telemetry (no auth required) with optional OpenSky route lookups.
- 60fps dead-reckoning radar UI with a GitHub Pages demo mode.
- Hardened Docker Compose stack, CI with format, lint, test, build, and smoke stages, and grouped Dependabot updates.
- Governance: PR and issue templates, branch protection guidance, security policy.

## Roadmap

- [ ] Persist flight history (SQLite/Timescale) for replay and daily traffic stats.
- [ ] Publish backend and frontend container images to GHCR on tagged releases.
- [ ] Frontend component tests (Vitest + Testing Library) and coverage reporting in CI.
- [ ] Airport arrival/departure boards built from flight-phase classification.
- [ ] Configurable regions beyond Massachusetts.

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

## Governance

[LICENSE](LICENSE) (MIT) · [SECURITY.md](SECURITY.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [Issue templates](.github/ISSUE_TEMPLATE/) · [PR template](.github/PULL_REQUEST_TEMPLATE.md)
