from __future__ import annotations

from datetime import datetime

from app.models import RawCandidate, ServiceName
from app.sources.base import SourceAdapter


class BlueskySource(SourceAdapter):
    id = "bluesky_public"
    name = "Bluesky"
    description = "Public posts searched through the Bluesky public AppView."
    access_method = "Unauthenticated public AppView read API"
    auth_required = False
    restrictions = "Public read endpoint. Platform rate limits apply; no unlimited-search guarantee."
    homepage = "https://bsky.app/"

    async def search(
        self,
        service: ServiceName,
        freshness_days: int,
        limit: int,
    ) -> list[RawCandidate]:
        output: list[RawCandidate] = []
        cutoff = self.since(freshness_days)
        seen_uris: set[str] = set()

        # Search multiple phrases: local South African terms plus broad intent.
        for query in self.queries(service)[:2]:
            response = await self.client.get(
                "https://public.api.bsky.app/xrpc/app.bsky.feed.searchPosts",
                params={"q": query, "limit": min(limit, 25), "sort": "latest"},
            )
            response.raise_for_status()
            payload = response.json()

            for item in payload.get("posts", []):
                post = item.get("post", {})
                record = post.get("record", {})
                text = str(record.get("text") or "")
                title = text[:120].replace("\n", " ").strip() or "Bluesky post"
                created_at = record.get("createdAt") or post.get("indexedAt")
                try:
                    published = datetime.fromisoformat(str(created_at).replace("Z", "+00:00")) if created_at else None
                except ValueError:
                    published = None
                if published and published < cutoff:
                    continue

                author = post.get("author", {})
                handle = author.get("handle")
                uri = str(post.get("uri") or "")
                if uri in seen_uris:
                    continue
                seen_uris.add(uri)
                rkey = uri.rsplit("/", 1)[-1] if uri else ""
                if not handle or not rkey:
                    continue
                output.append(RawCandidate(
                    source_id=self.id,
                    source_name=self.name,
                    service_hint=service,
                    title=title,
                    text=text,
                    url=f"https://bsky.app/profile/{handle}/post/{rkey}",
                    published_at=published,
                    author=str(handle),
                    profile_url=f"https://bsky.app/profile/{handle}",
                ))
        return output
