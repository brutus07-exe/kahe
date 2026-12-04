# KAHE Hackathon Portal — Implementation Plan

## Product and confirmed constraints

Build the 14 requested modules and preserve the distinction between event discovery, registration collection, and participation evidence verification. All application accounts must use the `@kahedu.edu.in` institutional domain. Roles are Administrator, Coordinator (also called Trainer), Viewer/Faculty, and Student; roles are assigned and enforced by the backend, never from client claims. The provided PowerPoint file was not included in the workspace, so the attached `kahe-front-end-design.zip` is the visual reference currently available. The user explicitly authorized implementation to begin.

## Architecture and technology

- **Frontend:** React + TypeScript + Vite, responsive, reusable components, and relative `/api` calls. The Vite dev server listens on preview port 3000 and proxies `/api` to FastAPI on port 8000.
- **Backend:** FastAPI, with the prompt's `backend/app` separation for routes, models, schemas, services, verification, integrations, and tests. API documentation is provided by FastAPI OpenAPI/Swagger.
- **Persistence:** Managed MySQL using SQLAlchemy and Alembic. Use foreign keys, indexes, constraints, migrations, short idle pool lifetime, and transactions for approval plus verified participation creation. The development database is shared with production; avoid destructive SQL and synthetic production metrics.
- **Authentication:** Institutional email/password (explicitly required in the supplied product specification), PBKDF2/bcrypt-class secure hashing, signed/opaque server-managed sessions, CSRF protection, rate limiting, domain validation, and server-side role authorization. Account provisioning and role assignment are admin-controlled. Secret values are environment-only.
- **Evidence storage:** Private object storage and metadata records; validate content signatures, file size, type, and duplicate hashes. Do not expose evidence with public URLs. Serve downloads only after ownership/role authorization using a short-lived signed URL or authenticated streaming.
- **Hackathon discovery and extraction:** Extend the pinned Go sidecar without rebuilding it. Keep its existing Fetcher interface and `GET /api/v1/hackathons` fields compatible, add nullable detail fields and `GET /api/v1/sources`, `/api/v1/stats`, and `/api/v1/hackathons/{id}`. Implement independently verified enrichments for all nine platform adapters, shared HTML/metadata extraction, stable multi-key deduplication, bounded request concurrency, and source-level health. The KAHE backend syncs normalized records into additive MySQL migrations on a configurable six-hour schedule, serves paginated/filterable stored data during scraper outages, and exposes authenticated per-student saves. Event details dynamically render only source-provided fields. Unknown locations remain in results but have no “Location unverified” label or unknown-location filter; show “Location to be announced” only when location is missing. Known-district filtering remains available.

## UI and design decisions

Use the supplied KAHE design ZIP's light surface palette (`#ffffff`, `#f1f5f9`, `#e2e8f0`), dark text (`#000000`, `#0f172b`), danger red (`#e40014`), 4px spacing grid, 12/24px rounded surfaces, and 150ms restrained interactions. The reference login screenshot includes a green mark and primary action; use a solid KAHE green accent sampled from that screenshot (approximately `#0aa84f`) for primary actions and verified states, with muted red/yellow/green statuses. Keep the administrative shell minimal, bright, and data-first: circular H mark, header/title, white central surface, thin dividers, no decorative dashboard/sidebar template, no gradients, no fabricated metrics. Responsive navigation may adapt on mobile. PowerPoint-specific layout fidelity is pending receipt of the missing deck.

## Project structure

```text
frontend/
  index.html
  src/
    app/                 # router, role-aware shell, page titles
    components/          # header, surfaces, forms, tables, status, dialog
    features/            # authentication, dashboard, events, imports, review, reports
    api/                 # typed API client and schemas
    styles/              # design tokens and responsive CSS
backend/
  app/
    main.py config.py database.py
    models/ schemas/ routes/
    services/collection/ services/normalization/
    services/reporting/ services/storage/
    verification/        # separate email parser/extractors/validators/decision engine
    integrations/        # base adapter and discovery/registration adapters
    utils/ tests/
  migrations/
  requirements.txt
README.md
PROGRESS.md
TODO.md
plan.md
```

## Database entities

Create relational records for users, student profiles, departments, hackathons, organizers, registration platforms, platform integrations, raw registrations, validated registrations, participation submissions, uploaded evidence files, email verification results, individual verification checks, certificate review records, participation records, coordinator remarks, audit logs, collection logs, user permissions, and submission status history. A student may join many events and submit multiple evidence items; a submission may carry multiple checks/review entries; manual decisions identify the reviewer; verified participation records retain their verification method; approval and participation creation are atomic; duplicate student/event participation is constrained unless an approved exception is introduced.

## Build sequence

1. Project foundation: runnable frontend/backend layout, managed DB connection, migration baseline, health endpoint, request/response conventions, design tokens, shared shell, README and progress tracking.
2. Authentication, institutional-domain policy, role management, and server-side permission dependencies.
3. Hackathon discovery and event details: enrich all nine Go source adapters in verified phases, preserve the v1 contract, store/sync normalized records, and add dynamic detail and student-save workflows without breaking district filtering.
4. Student registry, bulk student import, hackathon records, CSV/Excel registration preview/validation/import, raw data retention, idempotency and collection logs.
5. Student profiles and independent email/certificate submission paths; secure file storage and immutable evidence history.
6. Deterministic `.eml` parsing, sender/recipient/event validation, trustworthy-header analysis and structured SPF/DKIM/DMARC checks; uncertain cases remain manual, and evidence verification is not participation approval.
7. Coordinator review decisions with remarks/audit history and transactional verified participation records.
8. Database-backed dashboard, event/department/student reports, permission-checked CSV/Excel exports, integrations, admin settings, and role-specific views.
9. Critical-path tests, security hardening, deployment preparation, and runbook.

## External requirements / blockers

- A configured/verified public service URL or permission to run server-side source adapters is required for live hackathon discovery. The referenced repository itself documents a local API; it does not establish that a public endpoint is available.
- Real integration credentials are platform-specific; unconfigured integrations must be labeled accurately. CSV/Excel remains the fallback.
- Production authentication/session signing secret, secure storage credentials (provided by the managed runtime if available), and deployment values are runtime configuration, never committed.
- Malware scanning requires an available scanner/service; if none exists, disclose it and retain type/signature/size validation.
- The specified PowerPoint is still needed to verify all 21 slide-level UI references.
