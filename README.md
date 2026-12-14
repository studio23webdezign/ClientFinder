# ClientFinder

**A personal, zero-paid-API client discovery engine.**

ClientFinder discovers fresh public expressions of demand for graphic design, web development, and AI development/automation. It is a personal discovery tool — not a marketplace, job board, CRM, or SaaS product.

## Product rules

- Discovery runs only when the user presses **SEARCH NOW**.
- No database and no persistent lead storage.
- Search results exist only in memory for the current browser session. Refreshing or closing the page clears them.
- No accounts, profiles, saved leads, notes, contact management, or search history.
- Every result links to its original public source wherever possible.
- No paid APIs, search services, scraping services, AI APIs, proxies, subscriptions, trials, or credit-based dependencies.
- Prefer official free APIs, public RSS/Atom feeds, permitted public search, and open-source tools.
- Respect platform terms, rate limits, robots.txt, authentication, privacy law, and copyright.
- Never bypass logins, CAPTCHAs, private groups, or anti-bot protections.
- Never invent a person's identity, budget, deadline, contact details, or project requirements.
- Relevance and genuine buying intent matter more than raw result volume.

## Deployment: Render

The initial deployment is a single Docker-based Render Web Service:

- Next.js static-export PWA for the mobile-first interface.
- FastAPI for lightweight discovery endpoints and source adapters.
- One origin for the frontend and API.
- No Supabase, Postgres, SQLite, Redis, paid persistent disk, background worker, or scheduled crawler.
- No leads, post content, search results, or personal data are written to persistent server storage.

### Discovery execution

The user starts each run manually. The API queries permitted sources in bounded batches, normalises results, classifies buying intent, removes duplicates within the current run, and streams progress/results to the browser. The browser holds the returned results in volatile in-memory state only.

There is no automatic background discovery. A run that reaches its time or source budget stops cleanly and reports which sources were completed, skipped, or unavailable. A later SEARCH NOW starts a new run.

Render's Free web service can sleep when idle and its filesystem is ephemeral. This is acceptable for the stateless design: the next button press wakes the service, and no lead database needs to survive a restart. The UI must show a clear waking/connecting state.

## Repository layout

- `frontend/` — Next.js PWA interface.
- `backend/` — FastAPI API, discovery orchestration, and source adapters.
- `docs/` — architecture, source policy, and development roadmap.
- `Dockerfile` — builds and runs the frontend and API together.
- `render.yaml` — Render Blueprint for the web service.

## Local development

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Initial roadmap

1. App shell and Render deployment.
2. Source registry and source health reporting.
3. Manual SEARCH NOW orchestration with live progress.
4. First verified public RSS/API integrations.
5. Lead extraction, buying-intent scoring, and in-run deduplication.
6. Expand source coverage based on measured lead quality.

## Status

The repository is at its initial foundation stage. Discovery integrations are not yet active. The interface must never show mock opportunities as real leads.

## License

Project licensing and third-party source-specific terms will be documented before distribution.
