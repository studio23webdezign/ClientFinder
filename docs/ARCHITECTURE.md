# ClientFinder Architecture

## Product model

ClientFinder is a single-user, manual discovery tool. It has no database, authentication, accounts, saved records, search history, lead CRM, or scheduled crawling.

A user presses SEARCH NOW. The browser sends a bounded request to the API. The API calls configured public source adapters, normalises returned public posts, applies transparent rule-based buying-intent and service classification, removes duplicates within that run, and streams qualified opportunities and source progress to the browser.

The browser stores results only in React memory. A refresh, tab close, browser restart, service restart, or new search clears the previous result set.

## Deployment topology

    Android / Desktop Browser
              |
              | HTTPS - same origin
              v
          Render Web Service (Free)
              |
              +---- FastAPI
              |       |
              |       +---- Hacker News Search API (Algolia)
              |       +---- Bluesky public AppView
              |       +---- GitHub REST Issue Search
              |
              +---- Next.js static export
                      |
                      +---- PWA shell / CSS / JS / manifest

There is no database or persistent server-side state. The Render service is stateless. The static PWA shell is served by FastAPI from the Docker image.

Render Free services can spin down after 15 minutes of idle time and have ephemeral local filesystems. This design does not rely on long-running processes, local data files, persistent disks, cron jobs, or background workers. A cold start can delay the first request.

## Discovery lifecycle

1. Validate selected services, region preference, freshness window and per-source cap.
2. Create a bounded set of source-adapter and service tasks.
3. Run at most four external requests concurrently.
4. Each adapter queries its documented public endpoint with a short timeout.
5. Convert provider responses into a common RawCandidate record.
6. Classify service and buying intent using explicit phrase dictionaries.
7. Ignore low-intent and stale records.
8. Compute relevance, freshness and confidence scores with short explanations.
9. Canonicalise URLs and compute an in-run text fingerprint.
10. Stream lead, source_progress, and complete events using Server-Sent Events (SSE).
11. Discard server-side candidates when the request ends; the browser holds the displayed results in memory only.

## API contract

### GET /api/health

Returns API health and version.

### GET /api/v1/sources

Returns source adapter metadata. Configured means code exists; it does not guarantee that a provider is currently reachable.

### POST /api/v1/discover

Example request:

    {
      "services": ["graphic", "web", "ai"],
      "region": "south-africa-remote",
      "freshness_days": 14,
      "limit_per_source": 8
    }

The response is text/event-stream. Each SSE data line contains one JSON object.

Event types:

- started: total source/service tasks.
- lead: one qualified opportunity.
- source_progress: completed, failed, or empty source/service task.
- complete: total counts and duplicate count for this run.

The server caps the request count in adapter code and limits concurrency. It does not crawl arbitrary URLs or follow user-supplied links.

## Source adapter contract

Every adapter declares:

- Stable source ID and display name.
- Public homepage.
- Access method and authentication requirement.
- Known restrictions and rate-limit considerations.
- An async search(service, freshness_days, limit) method returning RawCandidate records.

Adapters must return source URLs, original publication timestamps when available, and author information only when publicly supplied by the source. If a source blocks or rate-limits the request, it is marked as failed for that task and the other sources continue.

## Scoring

The initial classifier is deterministic and model-free:

- HOT: explicit need, provider-seeking, hire, quote or commission language.
- WARM: purchase planning, comparisons or provider recommendations.
- POTENTIAL: a concrete website, design or business-process problem.
- LOW: no meaningful buying signal; excluded from displayed results.

Relevance is based on service-term matches, concrete requirements and intent. Freshness decays with age. Confidence is a heuristic score, not a statistical probability. Scores are intended to prioritise manual review, not to assert that a prospect will buy.

Region preference currently gives a modest ranking boost to publicly mentioned South African locations; it does not infer a location from the user's IP or profile and does not strictly filter all international posts.

## Data and privacy

- No Postgres, SQLite, Redis, Supabase or filesystem database.
- No leads or search responses are written to disk.
- No private groups, account-only content, CAPTCHA bypass, credential harvesting or hidden contact extraction.
- Public post excerpts are kept short and linked to their original source.
- No AI provider receives post content; classification is local Python rule-based logic.

## Known constraints

- Search coverage is limited to the configured sources and their indexes.
- Search API indexing may lag behind original publication.
- Some platforms do not offer free, permitted automated public search.
- API limits can change. A source may fail or return no results on a given run.
- Render Free service cold starts affect responsiveness.
- A manual search is bounded; it is not an exhaustive crawl of the internet.


## Multi-route discovery and South Africa priority

The automated adapters use multiple short, bounded query variations instead of one exact phrase. The first query for each service targets South African demand (for example, website developer South Africa or AI automation South Africa); a broader query follows to retain international opportunities. The Sources screen also exposes browser-assisted discovery routes across Google, Bing and DuckDuckGo, plus South African web/freelance communities, eTenders and MyBroadband Forum.

These browser-assisted channels are deliberately not represented as automated integrations. The backend does not scrape search-engine result pages or login-gated communities. This avoids unsupported claims about search API access, platform permissions or anti-bot restrictions.
