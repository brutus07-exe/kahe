# KAHE Hackathon Portal

Secure hackathon participation management for KAHE institutional users (`@kahedu.edu.in`). The application separates public event discovery from registration collection and student evidence verification.

## Current status

This repository is being built incrementally. See [PROGRESS.md](PROGRESS.md) for the verified delivered scope and blockers, and [TODO.md](TODO.md) for acceptance criteria. The supplied PowerPoint UI reference was not included; the provided design ZIP currently informs the palette and interaction style.

## Planned stack

- React + TypeScript + Vite frontend
- FastAPI backend under `backend/app/`
- Pinned MIT-licensed Go hackathon aggregator under `services/hackathon-api/`
- Managed MySQL with SQLAlchemy/Alembic
- Institutional email/password login, backend role-based access, and private evidence storage

## Development setup

Use `pnpm install`, `python3 -m pip install -r backend/requirements.txt`, then `pnpm dev` to start Vite on port 3000, FastAPI on port 8000, and the Go scraper on port 8080. The scraper needs Go 1.25.5 or newer and network access to upstream event sites. `pnpm typecheck`, `pnpm build`, `PYTHONPATH=backend pytest -q backend/app/tests`, and `cd services/hackathon-api && go test ./...` run the current checks. The managed database is configured through `DATABASE_URL`; `backend/app/services/bootstrap.py` creates the initial schema and reads the protected initial-account environment values at startup. It creates accounts only if they do not already exist, never overwrites existing password hashes, and persists scrypt hashes. Alembic-managed migrations are a next-phase item; the current `create_all` is only a minimal bootstrap for this fresh project. Never put production secrets in source control. The initial bootstrap creates two Student accounts and one Administrator from protected runtime values when the database is available; only salted scrypt password hashes are stored. These initial passwords should be rotated before production. Bootstrap secrets are currently project-protected environment values; do not print or commit them. The two initial Student passwords are low-strength and must be changed before exposing this system beyond a controlled development environment. Configure the KAHE institutional domain, database/runtime secrets, and any third-party adapter credentials in protected project settings.

## Hackathon discovery integration

The upstream service source is pinned at commit `44aa8ee24d6138994bf457a2890bb8189617e9f1` in `services/hackathon-api/`, with its MIT license and source attribution. It serves `GET /health` and `GET /api/v1/hackathons` on localhost port 8080. The FastAPI route `/api/discovery/hackathons` requires a signed-in portal session, validates optional source/mode filters, and proxies the documented JSON response. The discovery page shows upstream results and failure states; it does not seed sample events or treat listings as student registrations or approved participation.

The upstream README documents a local API, not a hosted public endpoint. In Preview, the service runs as a local sidecar. `HACKATHON_SCRAPER_URL` can point the FastAPI backend to a separately deployed instance when one is configured. A successful service health response alone does not guarantee that each third-party source returns events; the portal reports an empty response separately from service failure and explains that the upstream hides per-source fetch errors. A multi-stage `Dockerfile` and `backend/run_services.py` production supervisor are configured to build and run the frontend, FastAPI, and scraper in one container. The deploy health path is `/health`; the project was not published. Docker is unavailable in this sandbox, so the container image itself was not built or verified here. Keep production database and bootstrap values in protected runtime configuration, not in the image.

Discovery also supports a district filter. It matches district names from the pinned lookup file and a small explicit alias list; unmatched or ambiguous locations are labeled “Location unverified” and remain included by default, including while filtering to a known district. Users can opt out of unverified listings or view only those listings. Dataset provenance, MIT license, pin, and coverage caveat are documented in `frontend/src/data/README.md`.

## Security

The backend must enforce `@kahedu.edu.in` identity validation and role permissions. Evidence is private, and external event discovery is not registration verification. Discovery calls are session-protected; scraped event URLs are limited to HTTP(S) before rendering as external links.
