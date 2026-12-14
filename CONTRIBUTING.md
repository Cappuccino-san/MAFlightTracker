# Contributing to MAFlightTracker

Thank you for your interest in contributing to **MAFlightTracker** (Massachusetts Live Flight Tracker)! This project combines a Python FastAPI WebSocket telemetry backend with a React 19 + Vite + React-Leaflet 60fps radar frontend.

---

## Code of Conduct

All contributors are expected to uphold the [Contributor Covenant v2.1](CODE_OF_CONDUCT.md).

---

## Local Development Setup

### Prerequisites

- **Python**: >= 3.11 (with `pip`)
- **Node.js**: >= 22.x (with `npm`)
- **Docker & Docker Compose**: (optional, for containerized full-stack runs)
- **pre-commit**: (recommended for local secret scanning)

### Quick Environment Setup

```bash
git clone https://github.com/Cappuccino-san/MAFlightTracker.git
cd MAFlightTracker

# Bootstrap environment template (anonymous mode works out of the box)
cp .env.example .env

# Install backend dependencies (including test & lint tools)
pip install -r backend/requirements-dev.txt

# Install frontend dependencies
cd frontend && npm ci && cd ..

# (Optional) Install local pre-commit secret-scanning hooks
pip install pre-commit && pre-commit install
```

---

## Building, Linting, and Testing

All automated checks run 100% offline with deterministic fixtures and zero live credentials.

### Backend (`backend/`)

```bash
# Lint with Ruff
ruff check backend

# Run Pytest unit & WebSocket smoke tests
pytest -v backend/tests

# Start local development server
cd backend && python -m uvicorn main:app --reload --port 8000
```

### Frontend (`frontend/`)

```bash
cd frontend

# Lint with Oxlint
npm run lint

# Run Node unit tests
npm test

# Production build
npm run build

# Start Vite dev server (http://localhost:5173)
npm run dev
```

### Docker Full-Stack Verification

```bash
docker compose up --build -d
curl -fsS http://localhost:8000/health
curl -fsS http://localhost:5173/health
docker compose down
```

---

## Code Standards & Style Guidelines

- **Python (`backend/`)**: Follow PEP 8, pass `ruff format --check backend` and `ruff check backend` cleanly, and validate new environment variables in `backend/config.py` (`pydantic-settings`).
- **Frontend (`frontend/`)**: Pass `npm run lint` (Oxlint) with zero warnings/errors and keep pure telemetry/math helpers unit-tested under `frontend/src/utils/`.
- **Offline Determinism**: Never add unit tests that depend on live external APIs (ADSB.lol, OpenSky, HexDB).
- **Zero Secret Leaks**: Never commit `.env` files, API keys, or credentials. Always keep `.env.example` placeholder-only.

---

## Pull Request Guidelines

1. **Branch Naming**:
   - `feat/<short-description>` for new features
   - `fix/<short-description>` for bug fixes
   - `chore/<short-description>` for CI, Docker, dependencies, or documentation
2. **Commit Messages**:
   - Use Conventional Commits: `<type>(<scope>): <imperative summary>` (types: `feat`, `fix`, `chore`, `docs`, `style`, `test`, `refactor`, `ci`), e.g. `feat(ci): add lint and test workflow`.
3. **Verification**:
   - Ensure `ruff check backend`, `pytest -v backend/tests`, `npm run lint`, `npm test`, and `npm run build` all pass locally.
   - Complete the checklist in `.github/PULL_REQUEST_TEMPLATE.md`.

---

## Branch Protection (`main`)

Maintainers should enable the following under **GitHub → Settings → Branches → Add branch ruleset / protection rule** (target: `main`), or **Settings → Rules → Rulesets**:

- Require a pull request before merging, with at least **1 approving review** and stale-review dismissal on new commits.
- Require status checks to pass before merging (branches must be up to date):
  - `Secret Scan (Gitleaks)`
  - `Backend FastAPI (Python 3.11)` and `Backend FastAPI (Python 3.12)`
  - `Frontend React + Vite`
  - `Docker Compose Full-Stack Smoke Test`
- Require linear history (squash merges) and block force pushes and branch deletion.
- Do not allow bypassing the above settings (include administrators).
