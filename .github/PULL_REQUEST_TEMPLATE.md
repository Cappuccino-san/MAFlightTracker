## Summary of Changes

Provide a concise overview of the motivation, changes introduced, and impact on MAFlightTracker.

### Type of Change
- [ ] :bug: Bug fix (non-breaking change fixing an issue)
- [ ] :sparkles: New feature (non-breaking change adding functionality)
- [ ] :zap: Performance optimization (telemetry polling, 60fps animation, bundle size)
- [ ] :books: Documentation / Governance update
- [ ] :hammer_and_wrench: CI/CD, Docker, or Build automation

---

## Verification Checklist

| Component | Command | Result |
| :--- | :--- | :--- |
| **Backend Lint** | `ruff check backend` | [ ] Pass |
| **Backend Tests** | `pytest -v backend/tests` | [ ] Pass |
| **Frontend Lint** | `cd frontend && npm run lint` | [ ] Pass |
| **Frontend Tests** | `cd frontend && npm test` | [ ] Pass |
| **Frontend Build** | `cd frontend && npm run build` | [ ] Pass |
| **Docker Stack** | `docker compose config && docker compose build` | [ ] Pass |

- [ ] No real secrets, tokens, or `.env` files are included in this PR.
- [ ] All unit tests pass 100% offline with zero live credentials required.
- [ ] Documentation (`README.md`, `.env.example`) updated if configuration or behavior changed.

---

## Related Issues / Tickets

Closes #
