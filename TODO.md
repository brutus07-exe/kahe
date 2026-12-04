# Implementation outcomes

Acceptance clauses below preserve the user-specified behavior. Mark complete only when implemented and evidenced; unresolved external access stays open.

## 1. Authentication and role access
- [ ] Login accepts valid institutional email/password, applies `@kahedu.edu.in` allowlisting server-side for every account role, hashes passwords securely, manages sessions, handles failures, supports logout, and redirects according to role.
- [ ] Roles are Administrator, Coordinator/Trainer, Viewer/Faculty, and Student; initial provisioned accounts are only the requested Administrator and two Students, and all others must be explicitly provisioned; authorization is enforced on backend APIs, not only by hiding frontend controls.
- [ ] Administrator can manage accounts, role assignments, and account status. Coordinator/Trainer can review and import but cannot manage users. Viewer is read-only. Students can access only their own profile, submissions, evidence status, remarks, and history.
- [ ] Permission matrix: Admin may import, review, export, and manage users; Coordinator may import, review, export but not manage users; Viewer cannot import, review, export, or manage users; Student permissions are separate.

## 2. Reference design system and shared UI
- [ ] Keep the light/off-white page, white central application surfaces, green primary actions, dark navy/near-black text, muted grey secondary text, subtle borders, rounded cards, minimal shadows, status colors, clean table rows, generous whitespace, and consistent H header/title composition.
- [ ] Use the supplied ZIP palette, screenshot, spacing and interaction guidance; do not use dark/neon/gradient-heavy designs, oversized decorative cards, or a sidebar-heavy template that changes the composition. Responsive adaptations are allowed.
- [ ] Reuse header, cards, forms, tables, buttons, status labels, and modal/dialog components; provide realistic empty/loading/error/success feedback and make every implemented action functional.
- [ ] Inspect the PowerPoint's corresponding slide before finalizing each page once the missing PPTX is supplied; preserve specified page titles and terminology.

## 3. Dashboard
- [ ] Show total hackathons, total distinct submissions, verified participations, not-verified participations, verified participations by department, and quick actions for Import file, Review queue, and Export report.
- [ ] Metrics come from actual database records; department comparison uses green horizontal bars. Do not present illustrative sample statistics as production metrics.

## 4. Hackathon discovery and details
- [ ] Discovery is separate from registration collection; provide search, filters, event cards, event name, mode (Online/On-campus/Hybrid), source platform, Open/Closed status, and event details.
- [ ] Keep the existing district filter for locations that can be matched; unknown or ambiguous locations remain in the event results without a “Location unverified” label or unknown-location filter. Display “Location to be announced” when no usable location is supplied. Never invent an exact venue or coordinates.
- [ ] Each event card opens its own dynamic details URL. The details page displays available organizer, description/sections, platform, dates, registration status/link, mode, team requirements, eligibility, prize/rewards, media, contact/website, structured location and source/extraction timestamps; hide unavailable optional fields and state when a description or location is not supplied. Register opens only a validated original HTTP(S) source URL in a new tab and does not imply the student registered.
- [x] Replace the active Go scraper with the user-supplied Python scraper and adapt its six-source results to the existing `GET /api/v1/hackathons` (`platform`, `mode`, explicit refresh) and `GET /health` contract; preserve per-source status, stable event IDs, platform counts, timestamps, and `GET /api/v1/hackathons/{id}`. Keep discovery separate from registration collection and evidence verification, and do not claim coverage of ReSkilll, WhereUElevate, or Devnovate.
  - Verified integration: Unstop, Devfolio, Devpost, Hack2Skill, MLH, and HackerEarth only. The UI selector and FastAPI allowlist show these six; the Go repository is inactive reference code. Unsupported source fields stay null, relative dates and ambiguous prizes are not presented as verified, and explicit refresh controls bypass the 15-minute routine-read cache.

## 5. Participant registration collection
- [ ] Provide independent methods: configured platform API fetch and CSV/Excel upload. API method selects event/platform, fetches/normalizes registrations, and displays results.
- [ ] File method parses CSV/Excel, detects relevant columns, previews rows before import, validates email and required fields, shows invalid rows/reasons, and requires explicit confirmation. Display filename, detected row count, detected email column, and import summary. Never silently import malformed or unreviewed files.
- [ ] Preserve raw imported data; normalize email/event identifiers; validate required fields; detect duplicates; retain source; associate each record to an event; record collection logs; make imports idempotent where possible.

## 6. Student registry and profiles
- [ ] Registry contains student name, unique institutional email, department, and year; supports search by name/email, department filter, bulk import, profile view, duplicate prevention, and email uniqueness.
- [ ] Institutional email is the primary identity matching key. Student profiles show name, email, department, academic year, total events, methods used, and event/method/status history including registration-email, certificate, and verified participation records.

## 7. Student evidence submission
- [ ] Students can submit either method independently; do not require both. Registration-email method accepts original `.eml`, event selection, and submits for automated verification.
- [ ] Certificate method accepts PDF/JPG/PNG, certificate type (Participation/Winner/Runner-up/Other), event name, organizer, event date, achievement category; uploads enter coordinator review and are never automatically approved.
- [ ] Students see submission status and coordinator remarks and can resubmit evidence when requested.

## 8. Coordinator verification and decisions
- [ ] Queue table shows student, method, event, and status (Pending, Under Review, Verified, Rejected, Resubmission Required).
- [ ] Detail view shows identity, institutional email, evidence preview, extracted email verification information where relevant, verification results, and remarks.
- [ ] Coordinator can Approve, Reject, or Request resubmission. Every decision records reviewer ID, decision, remarks, timestamp, previous status, and new status.
- [ ] Award credit/points and create verified participation records only after approval, transactionally. Preserve distinct status transitions and review history.

## 9. Email verification engine
- [ ] Keep separate modules for `.eml` parsing, registration extraction, sender, recipient, and event validation, header analysis, DKIM, SPF, DMARC, and decision engine. Preserve original email for audit; treat parsed content as untrusted.
- [ ] Parse From, To, Return-Path, Delivered-To, X-Original-To, Subject, Date, Message-ID, Received, Authentication-Results, DKIM-Signature, body, and relevant attachments.
- [ ] Extract event, organizer, registration ID, participant name/email, team, registration date/status, and event URL.
- [ ] Compare sender and envelope domains against approved domains; detect lookalikes, suspicious display names, and inconsistencies. Match recipient against the authenticated KAHE student and official registry; reject other students/personal addresses/mismatches.
- [ ] Compare event, organizer, registration ID, participant/team, dates/status, and URL with the selected hackathon; flag mismatches and unclear registration status.
- [ ] Never trust arbitrary uploaded Authentication-Results or Received headers. Establish trusted receiving-server origin, independently validate DKIM, use trustworthy sending IP/path for SPF, and verify DMARC alignment. Report unavailable, inconclusive, failed, and successful checks separately.
- [ ] Each check returns name, status, extracted/expected values, reason, evidence, and timestamp. Deterministic decisions: strong trusted sender + matching recipient/event + strong header authentication → evidence verified; sender/recipient/event mismatch → rejected; SPF/DKIM/DMARC failure → rejected or investigate; missing/incomplete headers or unclear status → manual review. Insufficient/conflicting evidence never auto-approves. Evidence verified is not final participation approval.

## 10. Certificate verification
- [ ] Certificates require manual coordinator review. Check student and college identity, event/organizer/date consistency, suspicious metadata/integrity, duplicates, and decision audit.
- [ ] Validate actual file signature, type, and size; generate cryptographic hashes; store securely; support preview; record remarks and status transitions; preserve resubmission history. Metadata/OCR are supporting evidence only; never auto-approve from upload/OCR/metadata. Where available, coordinators can confirm via organizer record or official verification URL.

## 11. Reporting and analytics
- [ ] Hackathon report shows event, submissions, verified, not verified, event statistics, totals, dynamic `(verified submissions / total submissions) × 100`, and CSV/Excel exports.
- [ ] Department analytics show verified-only department counts and percentage share, with event and date/period filters and a bar chart. Only approved verified participation records contribute.
- [ ] Definitions are consistent and visible: submissions = distinct submissions; verified = approved participation records; not verified = submissions not approved; pending and rejected remain separately visible in operational views.
- [ ] Provide hackathon-wise, department-wise, individual history, verification summary, CSV and Excel exports; exports respect server-side permissions.
- [x] Preserve the supplied Python scraper's standalone report command and `all_hackathons.txt` output, while using the same six source functions in the active API service. Its report placeholders are not verified facts, and its coverage is not nine platforms.

## 12. Platform integrations and collection logs
- [ ] Show platform name, connection status, last successful sync, configure action; support API integrations, authorization status, connection testing, sync settings, and real error reporting. CSV/Excel always remains a fallback. Use independent adapters; never fabricate a connection.
- [ ] Log every collection attempt with timestamp, source, rows processed, result, and actual failure reason; cover successful/failed imports, API errors, authorization failures, validation errors, and retry of failed collection runs.

## 12A. Deep event extraction across all aggregator platforms
- [ ] Additional-platform enrichment remains a deferred requirement; this six-source Python replacement does not establish coverage of the former Go aggregator's other three sources or all rich detail fields.
- [ ] Preserve the existing `GET /api/v1/hackathons` route, filters, response fields, and compatible JSON date/location behavior while adding nullable organizer, description/sections, eligibility, competition format/rounds/tracks/problem statements, team requirements, dates, venue/location, prizes/benefits, registration, media, contacts/social links, extraction status/provenance, and raw source data.
- [ ] Implement platform-specific discovery/detail extraction for Devfolio, Unstop, Devpost, MLH, HackerEarth, Hack2Skill, ReSkill, WhereUElevate, and Devnovate. Verify official/public endpoints and actual response fields before use; do not invent endpoints or fields. Prefer fields already present in discovery responses and avoid unnecessary detail requests.
- [ ] Do not activate the Go HTML extraction path as part of this replacement. Any future additional-source/detail work must use verified source fields and keep missing values explicit.
- [ ] For Unstop, extract every supported field from listing responses first, including organization identifier, registration status, mode, HTML description and sections, eligibility, format/rounds, tracks/problems, team requirements, venue/location, prizes, event/registration dates, public URL, source update timestamp, and raw JSON. Fetch detail only for missing supported data; enrichment is not gated on a missing start date.
- [ ] Use configurable timeouts and bounded source requests; ordinary API reads use the cache, while a fresh scrape runs only on the first discovery-page load, full page reload, or explicit manual refresh.
- [ ] Expose structured per-platform fetch status, discovered/enriched/error counts, error message, duration and last-success time; distinguish successful zero results, failure, partial fetch, and partial extraction while allowing healthy platforms to return results.
- [ ] Deduplicate using source platform plus external ID and normalized URL, with title/organizer/date signals only as cautious supporting evidence; preserve source identifiers and never merge solely on identical titles. Add verified public `/api/v1/sources`, `/api/v1/stats`, and `/api/v1/hackathons/{id}` endpoints without breaking existing consumers.
- [ ] Test representative actual response fixtures for every platform as available, Unstop parsing, structured HTML sections, eligibility/team/location/date extraction, null/missing values, malformed HTML/JSON, timeout/source failures, partial extraction, deduplication, and backward-compatible serialization. Do not imply fields/endpoints exist without source evidence.

## 13. Admin settings and audit
- [ ] Manage user accounts, role assignments, account status, permissions; server enforces all permissions.
- [ ] Maintain audit history for authentication-sensitive/admin actions and every review decision; coordinator identity and immutable status transitions remain traceable.

## 14. Data model, API, and security
- [ ] Create relational entities for users, student profiles, departments, hackathons, organizers, registration platforms, integrations, raw and validated registrations, submissions, evidence files, email verification results/checks, certificate review records, participation records, remarks, audit logs, collection logs, permissions, and status history. Enforce relationships, foreign keys, indexes, uniqueness, and transactions; prevent duplicate student/event participation unless a supported exception is introduced.
- [ ] Expose authenticated, paginated, consistently validated APIs with proper status/error responses and OpenAPI docs for authentication, dashboard, events, collection/import, registry, submissions, email verification, certificate review/decisions, histories, analytics/exports, integrations/logs, and user administration.
- [ ] Implement secure password hashing, server-side RBAC, domain validation, input validation, parameterized SQL, secure upload checks and size limits, malware scan integration where available, private file storage and authorized short-lived downloads, audit trails, rate limiting, applicable CSRF protection, secure sessions, environment-based secrets, no public evidence access, and no cross-student access. Never execute uploaded content; treat external platform responses as untrusted.

## 15. Delivery and project operation
- [ ] Maintain runnable code during incremental development. Keep `README.md` setup/run instructions and `PROGRESS.md` completed/pending/blocked tracking updated.
- [ ] Preserve working project code; run focused tests/checks after each major outcome; resolve critical failures before proceeding to the next phase.
- [ ] Deployment documents runtime secrets, DB migrations, private storage, authentication, and checks. The PowerPoint UI reference is a known blocker until provided.
