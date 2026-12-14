# ClientFinder Architecture

## Product

ClientFinder is a single-user, mobile-first PWA for finding South African Facebook business pages that publicly list a website or custom-domain email address.

The result record contains only:
- Business name
- Facebook Page URL
- Website link listed on Facebook
- All qualifying business-domain email addresses listed on Facebook

Gmail, Yahoo, Outlook, Hotmail and other configured consumer email providers are filtered out. A result is retained when it has a website or at least one qualifying email. No website is opened.

## Runtime

    Android PWA
        |
        | same-origin HTTPS + Server-Sent Events
        v
    Render Docker web service
        |
        +-- FastAPI
        |     |
        |     +-- Playwright / headless Chromium
        |              |
        |              +-- Google search results
        |              +-- Public Facebook business pages
        |
        +-- Next.js static export

There are no third-party search APIs, Meta APIs, paid services, databases, background jobs or lead persistence.

## Discovery lifecycle

1. User enters a business category or search phrase and presses Start discovery.
2. FastAPI validates the search and bounded run settings.
3. Playwright opens Google in headless Chromium and searches for Facebook pages matching the phrase and South Africa.
4. The engine collects eligible Facebook Page URLs from the search results.
5. A shared navigation limiter enforces the configured 1–6 browser navigations per minute. Default is 3.
6. Facebook Pages are visited one at a time. No login, CAPTCHA solving, proxy rotation or access-control bypass is attempted.
7. The extractor reads the page title, visible page text, visible external links and mailto links.
8. It keeps website links exposed by Facebook and custom-domain emails, excluding configured free-mail providers.
9. Duplicate Facebook URLs are removed within the current run.
10. SSE events report progress and stream the final results and TXT text to the browser.
11. The browser holds results in React state and creates a local TXT download. The server writes nothing to disk.

If Google presents an automated-access challenge, the run stops. Facebook login-only pages are skipped; detected access challenges stop the run.

## Backend endpoint

POST /api/v1/facebook-discover

Request:

    {
      "search_term": "Beauty Salon",
      "pages_per_minute": 3,
      "google_pages": 2,
      "max_facebook_pages": 8
    }

The response is text/event-stream with started, progress, complete or error events. The complete event includes result objects and a plain-text export string.

GET /api/health returns service health.

## Constraints

- Search coverage depends on what Google indexes and what Facebook makes publicly viewable.
- Facebook may render contact details dynamically or require login, so not every page can be inspected.
- Google may present an access challenge and stop a run.
- A custom-domain email is not proof that the mailbox exists.
- A listed website is recorded but never visited or tested.
- The Render free instance may sleep and needs browser-memory validation during deployment.
- Results are session-only and disappear when the browser session is refreshed or closed.
