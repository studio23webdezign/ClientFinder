# ClientFinder

**A personal, zero-paid-API client discovery engine.**

ClientFinder helps discover public expressions of demand for graphic design, web development, and AI development/automation. It is a personal research and opportunity-finding tool — not a marketplace, job board, CRM, or SaaS product.

## Non-negotiable principles

- No paid APIs, search providers, scraping services, AI APIs, proxies, subscriptions, trials, or credit-based dependencies.
- Prefer official free APIs, public RSS/Atom feeds, permitted public search, and open-source technology.
- Respect platform terms, rate limits, robots.txt, authentication, privacy law, and copyright.
- Never bypass logins, CAPTCHAs, private groups, or anti-bot protections.
- Never invent a person's identity, budget, deadline, contact details, or project requirements.
- Every opportunity must retain its original source URL where available.
- Relevance and genuine buying intent matter more than raw result volume.

## Deployment decision: Render

The deployment target is **Render**. The initial deployment is designed as one Docker-based Render Web Service on the Free plan:

- Next.js static export for the mobile-first PWA interface.
- FastAPI for lightweight, stateless discovery endpoints.
- One origin for frontend and API.
- No Render Postgres, paid persistent disk, paid worker, or paid cron dependency.
- Opportunity records, saved items, notes, and settings are planned to live in browser IndexedDB, with JSON export/backup.

### Important Free-plan limitations

Render Free web services spin down after 15 minutes without inbound traffic, can take about a minute to wake, and have an ephemeral filesystem. Free services receive 750 instance-hours per workspace per month. Free Render Postgres expires after 30 days. Background workers, cron jobs, and persistent disks are not available on the Free plan. Therefore ClientFinder must not store its only copy of leads in server files or depend on Render Postgres, a continuously running worker, or Render Cron.

This means the first cloud version supports **user-initiated, bounded discovery runs**, not guaranteed 24/7 scheduled crawling. Deeper crawling, local AI, and independent scheduling can later be provided by an optional desktop/local worker without introducing paid services.

## Repository layout

- `frontend/` — Next.js static-export PWA.
- `backend/` — FastAPI application and source-adapter framework.
- `docs/` — architecture, decisions, and development roadmap.
- `Dockerfile` — builds the static frontend and packages it with FastAPI.
- `render.yaml` — Render Blueprint for the Free web service.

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

The frontend is configured to use the local API at `http://127.0.0.1:8000` during development. Production serves the exported frontend and API from the same Render service.

## Project status

The repository foundation is being established. Source integrations are not yet active. The first implementation milestone is the app shell, health endpoint, deployment configuration, and documented zero-cost architecture. The next milestone is the source registry and first permitted RSS/API adapters.

## License

Project licensing and third-party source-specific terms will be documented before distribution.