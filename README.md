# ClientFinder

**A personal, mobile-first South African Facebook business discovery tool.**

ClientFinder searches Google for publicly indexed Facebook business pages, inspects accessible pages sequentially, and extracts only contact details displayed on those Facebook pages.

## Result fields

- Business name
- Facebook page URL
- Website address listed on Facebook
- Business-domain email addresses listed on Facebook

Free email providers are excluded, including Gmail, Googlemail, Yahoo, Outlook, Hotmail, Live, MSN, iCloud, AOL, Proton, GMX and other configured consumer email domains.

A page is retained when it exposes a website or at least one qualifying business-domain email. A website is never opened or crawled.

## Product rules

- Search runs only when the user presses **Start discovery**.
- South African businesses are prioritised in the Google query.
- Browser automation is headless and sequential.
- Default rate limit: 3 browser page navigations per minute.
- Default run limit: 2 Google result pages and 8 Facebook pages.
- No database, accounts, search history, lead storage, CRM or background schedule.
- Results remain in browser memory for the current session.
- Export is a plain-text TXT file.
- No paid search API, Meta API, scraping service, proxy or AI service.
- The browser does not sign in, solve CAPTCHAs, bypass access controls or use proxies.
- If Google presents an access challenge, the run stops. If Facebook requires login, that page is skipped; if an access challenge is detected, the run stops.
- Only website links and email addresses displayed by Facebook are collected. ClientFinder does not visit those websites.
- No phone numbers are collected.

## Technology

- Frontend: Next.js, React, TypeScript, Lucide and mobile-first CSS.
- Backend: Python and FastAPI.
- Browser: Playwright with headless Chromium.
- Extraction: DOM text, visible links and mailto links.
- Email filtering: local Python rules.
- Export: in-memory TXT generation.
- Deployment: one Docker-based Render web service.
- Persistence: none.

## Discovery flow

1. The user enters a business search term, such as Beauty Salon.
2. The backend opens a Google search for site:facebook.com plus the term and South Africa.
3. Facebook Page URLs are collected from the Google result page.
4. Each eligible Facebook Page is opened sequentially in the headless browser.
5. The engine reads the page title, visible text and visible links.
6. It extracts the business name, Facebook URL, listed external website links and custom-domain email addresses.
7. Free email providers and duplicate Page URLs are excluded.
8. The results and TXT text are streamed to the browser.
9. The browser offers a TXT download. Nothing is written to a database or server file.

## Backend endpoints

### GET /api/health

Returns API health and version.

### POST /api/v1/facebook-discover

Streams Server-Sent Events (SSE). Request:

    {
      "search_term": "Beauty Salon",
      "pages_per_minute": 3,
      "google_pages": 2,
      "max_facebook_pages": 8
    }

The rate is bounded to 1–6 page navigations per minute. The run limits are validated by the backend. Event types are started, progress, complete and error. The complete event includes results and a ready-to-download txt string.

## Local development

Backend:

    cd backend
    python -m venv .venv
    # Linux/macOS/Termux: source .venv/bin/activate
    pip install -r requirements-dev.txt
    python -m playwright install chromium
    uvicorn app.main:app --reload --port 8000

Frontend:

    cd frontend
    cp .env.local.example .env.local
    npm install
    npm run dev

The local frontend points to http://127.0.0.1:8000.

## Tests

    cd backend
    pip install -r requirements-dev.txt
    pytest -q

The extraction tests do not open Google or Facebook. Live discovery should be tested separately and may return fewer results depending on public page visibility and platform availability.

## Deployment

The Dockerfile installs Chromium and its Linux dependencies for headless Playwright operation. Render's free service may sleep when idle; the first search after inactivity may take longer to start. Browser memory and request duration must be validated during the first live deployment.

## Current sprint

Sprint 1 provides the original stateless PWA and FastAPI foundation.

Sprint 2 adds the focused Facebook business discovery workflow, headless sequential browser engine, custom-domain email filtering, TXT export and simplified mobile interface.
