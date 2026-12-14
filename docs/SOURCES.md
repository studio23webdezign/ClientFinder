# Initial Public Source Integrations

These are the first configured adapters. Each one has a different search scope; none should be described as an exhaustive or guaranteed real-time feed.

## 1. Hacker News Search

- Homepage: https://news.ycombinator.com/
- API: https://hn.algolia.com/api
- Endpoint used: GET https://hn.algolia.com/api/v1/search_by_date
- Authentication: No API key is used by this adapter.
- Coverage: Public HN stories and comments returned by the HN Search service.
- Freshness: Sorted by newest first; indexing delay is outside ClientFinder's control.
- Limitations: The API documentation does not publish a guaranteed rate allowance or service-level agreement. ClientFinder caps each query and performs only a small fixed number of queries per manual run.
- Priority: Early test source for founder discussions, project requests and developer recommendations.

## 2. Bluesky public AppView

- Homepage: https://bsky.app/
- API reference: https://docs.bsky.app/docs/api/app-bsky-feed-get-feed
- Endpoint used: GET https://public.api.bsky.app/xrpc/app.bsky.feed.searchPosts
- Authentication: The official API reference describes most app.bsky GET requests as public and identifies public.api.bsky.app for unauthenticated reads.
- Coverage: Public posts found by Bluesky's post-search endpoint.
- Freshness: The adapter requests latest results and enforces the selected publication-age window.
- Limitations: Search is limited to what the AppView indexes and exposes. Do not assume a fixed public rate allowance or full network coverage. Respect any 429/403 response and provider policies.
- Priority: High-value social discovery test source because public posts can include direct first-person requests.

## 3. GitHub public Issues Search

- Homepage: https://github.com/
- API documentation: https://docs.github.com/en/rest/search/search
- Endpoint used: GET https://api.github.com/search/issues
- Authentication: The initial adapter uses unauthenticated access to public issues.
- Documented search limit: GitHub documents a limit of 10 search requests per minute for unauthenticated requests. The adapter uses at most one search request per selected service in one manual run. The app does not repeatedly poll.
- Query constraints: GitHub documents a maximum of 256 characters and no more than five AND/OR/NOT operators in a search query.
- Coverage: Public, open issue records. Pull requests are excluded.
- Limitations: GitHub issues are not a freelance marketplace. Many results are feature requests, bug reports or developer support questions rather than direct client enquiries; they must pass the intent classifier and still require human verification.
- Priority: Medium; useful for specialised development requests, but expect false positives.

## Source status vocabulary

- Configured: An adapter is present in the code and will be attempted during a search.
- Succeeded: The provider responded to that source/service task.
- Failed: The provider returned an error, timed out or rate-limited the request.
- No match: The provider returned successfully, but no candidate passed the lead classifier.

A configured adapter is not proof that the provider is online or that any result is a genuine customer. Always open the original post and review context before contacting anyone.

## Not yet integrated

Facebook, LinkedIn, X, Instagram and TikTok are included as manual discovery routes for publicly indexed posts. They are not automatically scraped. Direct platform search may require sign-in and only content the platform makes public should be reviewed. Private groups, login-restricted posts and bypassing platform controls remain out of scope. Reddit, freelance marketplaces, Gumtree and job boards require separate review before any automated integration.


## Additional discovery channels — South Africa first

**Tender discovery is excluded from ClientFinder.** The app is focused on direct public requests from individuals and businesses, especially social-media posts, rather than formal procurement notices.

ClientFinder now uses more than API calls. The following manual discovery routes are surfaced in the Sources screen. They open public search pages or public opportunity hubs in the user's browser; they are not silently scraped by the backend.

| Channel | URL | Opportunity value | Automated access status |
|---|---|---|---|
| Google targeted search | https://www.google.com/ | Publicly indexed direct requests, recommendations, and social posts | Manual browser search; no Google Search API dependency |
| Facebook public posts | https://www.facebook.com/search/posts/ | Public requests and recommendations from people and businesses | Manual platform search and public indexed search only |
| LinkedIn public posts | https://www.linkedin.com/search/results/content/ | Public business posts seeking design, web and AI services | Manual platform search and public indexed search only |
| X public posts | https://x.com/search | Public posts containing direct service requests | Manual platform search |
| Instagram public posts | https://www.instagram.com/ | Public business posts and indexed service requests | Search-engine index only; manual review |
| TikTok public posts | https://www.tiktok.com/ | Public business-owner videos/posts describing project needs | Search-engine index only; manual review |
| Bing targeted search | https://www.bing.com/ | Independent index for public pages and posts | Manual browser search; no automated scraping |
| DuckDuckGo targeted search | https://duckduckgo.com/ | Alternative index and query route | Manual browser search; no automated scraping |
| Website Design Community of South Africa | https://www.webdesignsouthafrica.co.za/ | Local web/design jobs, freelance gigs and quote requests | Public browsing; no public API verified |
| Freelance Hub SA | https://www.freelancehubsa.co.za/ | South African web development and graphic design project listings | Public browsing; no public API verified |
| MyBroadband Forum | https://mybroadband.co.za/forum/ | South African technology and business discussions | Manual browsing recommended; RSS access has been reported as intermittent due to Cloudflare |

### South African search priority

The first query used by the Hacker News and Bluesky adapters now targets South African intent, with phrases such as logo designer South Africa, website developer South Africa and AI automation South Africa. Additional phrases target Durban and Johannesburg. Broader intent phrases remain in the same run so international remote opportunities are not excluded.

### Important distinction

- API integrations are searched automatically when SEARCH NOW is pressed.
- Search-engine and community links are browser-assisted discovery channels; the user opens them and checks the original page.
- Social search is deliberately limited to public posts/pages. Search engines only expose what they have indexed, and platform-native search may require sign-in. Neither route provides complete coverage of newly published content, private groups or restricted posts.
