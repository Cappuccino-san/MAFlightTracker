## Summary

Concise overview of the motivation and impact of this change on MAFlightTracker.

## Changes

-

### Type of Change

- [ ] Bug fix (non-breaking change fixing an issue)
- [ ] New feature (non-breaking change adding functionality)
- [ ] Performance optimization (telemetry polling, 60fps animation, bundle size)
- [ ] Documentation / governance update
- [ ] CI/CD, Docker, or build automation

## Verification / Tests

| Component | Command | Result |
| :--- | :--- | :--- |
| **Backend Format + Lint** | `ruff format --check backend && ruff check backend` | [ ] Pass |
| **Backend Tests** | `pytest -v backend/tests` | [ ] Pass |
| **Frontend Lint** | `cd frontend && npm run lint` | [ ] Pass |
| **Frontend Tests** | `cd frontend && npm test` | [ ] Pass |
| **Frontend Build** | `cd frontend && npm run build` | [ ] Pass |
| **Docker Stack** | `docker compose config && docker compose build` | [ ] Pass |

## Pre-merge Checklist

- [ ] Code is formatted and lint-clean (Ruff, Oxlint).
- [ ] All tests pass locally and in CI.
- [ ] Commits follow Conventional Commits (`<type>(<scope>): <summary>`).
- [ ] No secrets, tokens, credentials, or `.env` files are included.
- [ ] Documentation (`README.md`, `.env.example`) updated if configuration or behavior changed.

## Related Issues

Closes #
