# KAHE Hackathon Portal

Secure hackathon participation management for KAHE institutional users (`@kahedu.edu.in`). The application separates public event discovery from registration collection and student evidence verification.

## Current status

This repository is being built incrementally. See [PROGRESS.md](PROGRESS.md) for the verified delivered scope and blockers, and [TODO.md](TODO.md) for acceptance criteria. The supplied PowerPoint UI reference was not included; the provided design ZIP currently informs the palette and interaction style.

## Planned stack

- React + TypeScript + Vite frontend
- FastAPI backend under `backend/app/`
- User-supplied six-platform Python scraper API/report CLI under `services/hackathon-api/tools/`; the MIT-licensed Go source is retained as an inactive reference only
- Managed MySQL with SQLAlchemy/Alembic
- Institutional email/password login, backend role-based access, and private evidence storage

## Development setup

Use `pnpm install`, `python3 -m pip install -r backend/requirements.txt -r services/hackathon-api/tools/requirements.txt`, then `pnpm dev` to start Vite on port 3000, FastAPI on port 8000, and the Python scraper API on port 8080. The scraper needs network access to public source sites. `pnpm typecheck`, `pnpm build`, `PYTHONPATH=backend pytest -q backend/app/tests`, `python -m pytest -q services/hackathon-api/tools`, and `cd services/hackathon-api && go test ./...` (archival reference only) run the current checks. The managed database is configured through `DATABASE_URL`; `backend/app/services/bootstrap.py` creates the initial schema and reads the protected initial-account environment values at startup. It creates accounts only if they do not already exist, never overwrites existing password hashes, and persists scrypt hashes. Alembic-managed migrations are a next-phase item; the current `create_all` is only a minimal bootstrap for this fresh project. Never put production secrets in source control. The initial bootstrap creates two Student accounts and one Administrator from protected runtime values when the database is available; only salted scrypt password hashes are stored. These initial passwords should be rotated before production. Bootstrap secrets are currently project-protected environment values; do not print or commit them. The two initial Student passwords are low-strength and must be changed before exposing this system beyond a controlled development environment. Configure the KAHE institutional domain, database/runtime secrets, and any third-party adapter credentials in protected project settings.

## Hackathon discovery integration

The active scraper is the supplied Python implementation. It serves `GET /health`, `GET /api/v1/hackathons` (including platform/mode filters and explicit `refresh=true`), `GET /api/v1/hackathons/{id}`, `GET /api/v1/sources`, and `GET /api/v1/stats` on localhost port 8080. It covers six sources only: Unstop, Devfolio, Devpost, Hack2Skill, MLH, and HackerEarth. The former Go source from `0xarchit/hackathon-api` remains in the repository for reference but is not built or launched. The FastAPI route `/api/discovery/hackathons` requires a signed-in portal session and proxies normalized JSON. Event IDs are stable, date/prize values are normalized only when supported by source data, and missing details remain null. Discovery is separate from registration collection and evidence verification; no sample events are substituted.

In Preview, the Python service runs as a local sidecar. `HACKATHON_SCRAPER_URL` can point the FastAPI backend to a separately deployed instance when configured. Routine list reads use a 15-minute cache; the first discovery-page load, full page reload, and manual refresh explicitly request a fresh scrape, while returning from an event details view uses the cache. A successful health response alone does not guarantee all source sites return events; per-source outcomes are exposed through `/api/v1/sources` and `/api/v1/stats`. The Dockerfile and `backend/run_services.py` run the frontend, FastAPI, and Python scraper in one container. The deploy health path is `/health`. Docker is unavailable in this sandbox, so the container image itself was not built or verified here. Do not publish unless explicitly requested; keep production database and bootstrap values in protected runtime configuration, not in the image.

Discovery also supports a district filter. It matches district names from the pinned lookup file and a small explicit alias list; unmatched or ambiguous locations are labeled “Location unverified” and remain included by default, including while filtering to a known district. Users can opt out of unverified listings or view only those listings. Dataset provenance, MIT license, pin, and coverage caveat are documented in `frontend/src/data/README.md`.

## Security

The backend must enforce `@kahedu.edu.in` identity validation and role permissions. Evidence is private, and external event discovery is not registration verification. Discovery calls are session-protected; scraped event URLs are limited to HTTP(S) before rendering as external links.
