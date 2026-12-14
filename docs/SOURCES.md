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

Facebook, LinkedIn, X, Instagram, TikTok, Reddit, freelance marketplaces, Gumtree, job boards and most private community platforms are deliberately not scraped. Each needs a separate review of its official API, free access rules, permitted automation and terms before implementation.
