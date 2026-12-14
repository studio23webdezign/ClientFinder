from __future__ import annotations

from datetime import datetime, timezone

import httpx

from app.models import RawCandidate, ServiceName
from app.sources.base import SourceAdapter


class HackerNewsSource(SourceAdapter):
    id = "hackernews_algolia"
    name = "Hacker News"
    description = "Public HN stories and comments indexed by the HN Search API."
    access_method = "Public HN Search API (Algolia)"
    auth_required = False
    restrictions = "Public search endpoint; no API key required. No published service-level SLA or guaranteed freshness."
    homepage = "https://news.ycombinator.com/"

    async def search(
        self,
        service: ServiceName,
        freshness_days: int,
        limit: int,
    ) -> list[RawCandidate]:
        output: list[RawCandidate] = []
        for query in self.queries(service)[:2]:
            response = await self.client.get(
                "https://hn.algolia.com/api/v1/search_by_date",
                params={
                    "query": query,
                    "tags": "(story,comment)",
                    "numericFilters": f"created_at_i>{int(self.since(freshness_days).timestamp())}",
                    "hitsPerPage": limit,
                },
            )
            response.raise_for_status()
            payload = response.json()
            for hit in payload.get("hits", []):
                object_id = str(hit.get("objectID") or "")
                if not object_id:
                    continue
                title = hit.get("title") or hit.get("story_title") or "Hacker News discussion"
                text = hit.get("comment_text") or hit.get("story_text") or ""
                is_comment = "comment" in (hit.get("_tags") or [])
                url = f"https://news.ycombinator.com/item?id={object_id}" if is_comment else (hit.get("url") or hit.get("story_url") or f"https://news.ycombinator.com/item?id={object_id}")
                created_at = hit.get("created_at")
                try:
                    published = datetime.fromisoformat(created_at.replace("Z", "+00:00")) if created_at else None
                except (ValueError, AttributeError):
                    published = None
                author = hit.get("author")
                output.append(RawCandidate(
                    source_id=self.id,
                    source_name=self.name,
                    service_hint=service,
                    title=str(title),
                    text=str(text),
                    url=str(url),
                    published_at=published,
                    author=str(author) if author else None,
                    profile_url=f"https://news.ycombinator.com/user?id={author}" if author else None,
                ))
        return output
