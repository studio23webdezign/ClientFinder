# ClientFinder

**A personal, zero-paid-API client discovery engine.**

ClientFinder searches permitted public sources for people and businesses expressing a need for graphic design, web development, and AI development or automation. It is a personal discovery tool — not a marketplace, job board, CRM, or SaaS product.

## Product rules

- Discovery runs only when the user presses SEARCH NOW.
- No database and no persistent lead storage.
- Results exist only in browser memory for the current session. Refreshing or closing the page clears them.
- No accounts, saved leads, notes, or search history.
- No paid APIs, search services, scraping services, AI APIs, proxies, subscriptions, trials, or credit-based dependencies.
- Prefer official public APIs and permitted public discovery methods.
- Respect platform terms, rate limits, authentication, privacy law, and copyright.
- Never bypass logins, CAPTCHAs, private groups, or anti-bot protections.
- Never invent a person's identity, budget, deadline, contact details, or project requirements.
- Every opportunity should link to its original public source.

## Current stack

- Frontend: Next.js, React, TypeScript, Lucide icons and custom mobile-first CSS.
- Backend: Python, FastAPI and HTTPX.
- Live results: Server-Sent Events (SSE).
- Classification: Local, rule-based service and buying-intent scoring.
- Deployment: One Docker-based Render Web Service.
- Persistence: None. The PWA service worker caches only the static app shell and never caches API/search results.

## Initial connected discovery sources

1. Hacker News Search API (Algolia): public stories and comments, sorted by date.
2. Bluesky public AppView: unauthenticated public post search.
3. GitHub REST Issue Search: public open issues; unauthenticated search is rate-limited.

The first search phrases prioritise South African enquiries (including Durban, KZN, Johannesburg and Cape Town) while retaining broader international searches. The Sources screen also includes browser-assisted search-engine queries and South African opportunity hubs. These are clearly marked as manual channels, not automated API integrations.

These sources are configured, not guaranteed to be online or to return leads. Review the source notes in docs/SOURCES.md before relying on their results. More sources will be added only after their public access method, free restrictions and automation rules are checked.

## Deployment: Render

The repository includes render.yaml and a Dockerfile for one Render Free web service.

Render Free web services can spin down after 15 minutes without inbound traffic, take about a minute to wake, and have an ephemeral filesystem. This application is stateless and does not rely on persistent disks, databases, cron jobs or background workers. The first SEARCH NOW request may incur a cold start.

## Local development

Run the API in terminal 1:

    cd backend
    python -m venv .venv
    # Windows: .venv\\Scripts\\activate
    # Linux/macOS: source .venv/bin/activate
    pip install -r requirements-dev.txt
    uvicorn app.main:app --reload --port 8000

Run the frontend in terminal 2:

    cd frontend
    cp .env.local.example .env.local
    npm install
    npm run dev

The local frontend points to http://127.0.0.1:8000. Production uses same-origin API requests.

## Tests

From the backend directory:

    pip install -r requirements-dev.txt
    pytest

## Repository guide

- frontend/ — PWA interface, styles, manifest and service worker.
- backend/app/ — FastAPI routes, request models, scoring and source adapters.
- backend/tests/ — intent scoring and URL normalisation tests.
- docs/ARCHITECTURE.md — discovery lifecycle and API contract.
- docs/SOURCES.md — first source integrations and restrictions.
- Dockerfile and render.yaml — Render deployment.

## Current status

Sprint 1 foundation is on branch sprint-01-foundation. The PWA shell, stateless discovery API, three source adapters, intent scoring, in-run deduplication, progress stream, Render build configuration and initial tests are in place. The next step is build/test validation and the first Render deployment.

No demo or synthetic lead records are displayed as genuine opportunities.
