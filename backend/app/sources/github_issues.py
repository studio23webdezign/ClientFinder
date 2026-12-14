from __future__ import annotations

from datetime import datetime

from app.models import RawCandidate, ServiceName
from app.query_builder import github_issue_query
from app.sources.base import SourceAdapter


class GitHubIssuesSource(SourceAdapter):
    id = "github_issues"
    name = "GitHub public issues"
    description = "Open public issue discussions that may contain explicit requests for development help."
    access_method = "Official GitHub REST Search API"
    auth_required = False
    restrictions = "Unauthenticated search is limited to 10 requests per minute. Public issue results only; search may be incomplete."
    homepage = "https://github.com/"

    async def search(
        self,
        service: ServiceName,
        freshness_days: int,
        limit: int,
    ) -> list[RawCandidate]:
        since_date = self.since(freshness_days).date().isoformat()
        query = github_issue_query(service, since_date)
        response = await self.client.get(
            "https://api.github.com/search/issues",
            params={"q": query, "per_page": min(limit, 20), "sort": "created", "order": "desc"},
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        response.raise_for_status()
        output: list[RawCandidate] = []
        for item in response.json().get("items", []):
            if item.get("pull_request"):
                continue
            user = item.get("user") or {}
            created_at = item.get("created_at")
            try:
                published = datetime.fromisoformat(str(created_at).replace("Z", "+00:00")) if created_at else None
            except ValueError:
                published = None
            login = user.get("login")
            output.append(RawCandidate(
                source_id=self.id,
                source_name=self.name,
                service_hint=service,
                title=str(item.get("title") or "GitHub issue"),
                text=str(item.get("body") or ""),
                url=str(item.get("html_url") or ""),
                published_at=published,
                author=str(login) if login else None,
                profile_url=str(user.get("html_url")) if user.get("html_url") else None,
            ))
        return output
