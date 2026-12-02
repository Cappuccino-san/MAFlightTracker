# Security Policy & Vulnerability Reporting

## Supported Versions

Only the active `main` branch and latest release receive security patches and dependency updates:

| Version | Supported          | Severity Classes Accepted |
| ------- | ------------------ | ------------------------- |
| `main`  | :white_check_mark: | Critical, High, Medium    |
| Older   | :x:                | None (Unsupported)        |

---

## Reporting a Vulnerability

If you discover a security vulnerability in **MAFlightTracker** (e.g., XSS in map/flight tooltips, WebSocket denial-of-service, SSRF in upstream ADS-B/HexDB/OpenSky lookups, CORS misconfiguration, or container privilege escalation), please **do not open a public GitHub issue**.

### Coordinated Disclosure Procedure

1. **Private Report**:
   - Use GitHub's **Private Vulnerability Reporting** via the repository's **Security -> Advisories -> Report a vulnerability** page:
     `https://github.com/Cappuccino-san/MAFlightTracker/security/advisories/new`
   - Include a clear subject line: `[SECURITY] MAFlightTracker - <Component> - <Brief Summary>`.

2. **Required Information**:
   - **Component Affected**: (`backend/` FastAPI & WebSocket server, `frontend/` React/Leaflet UI, Docker/Nginx proxy, or CI/CD workflows)
   - **Steps to Reproduce**: Minimal reproduction steps, payload, or configuration.
   - **Impact Assessment**: Potential security or availability impact.
   - **Suggested Remediation**: Optional patch or mitigation guidance.

3. **Response SLAs**:
   - **Initial Acknowledgement**: Within 48 hours.
   - **Triage & Severity Assessment**: Within 5 business days.
   - **Fix & Coordinated Disclosure**: Target 14 business days for High/Critical issues.

---

## Secure Engineering Practices

- **Zero Tracked Secrets**: Automated `gitleaks` full-history scanning runs on every push and pull request in CI, backed by local `.pre-commit-config.yaml` hooks.
- **Validated Configuration**: `backend/config.py` validates all environment variables at startup using Pydantic `BaseSettings` with safe anonymous-mode defaults.
- **Container Hardening**: Docker images run as non-root users on pinned base images with explicit `.dockerignore` secret exclusions.
- **Automated Dependency Hygiene**: Weekly Dependabot scans monitor `pip`, `npm`, `docker`, and `github-actions` dependencies.
