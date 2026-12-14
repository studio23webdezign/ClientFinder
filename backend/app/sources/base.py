from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone

import httpx

from app.models import RawCandidate, ServiceName
from app.query_builder import queries_for


class SourceAdapter(ABC):
    id: str
    name: str
    description: str
    access_method: str
    auth_required: bool
    restrictions: str
    homepage: str

    def __init__(self) -> None:
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(12.0, connect=5.0),
            follow_redirects=True,
            headers={"User-Agent": "ClientFinder/0.1 (personal public-opportunity discovery)"},
        )

    async def close(self) -> None:
        await self.client.aclose()

    def queries(self, service: ServiceName) -> tuple[str, ...]:
        return queries_for(service)

    def since(self, days: int) -> datetime:
        return datetime.now(timezone.utc) - timedelta(days=days)

    @abstractmethod
    async def search(
        self,
        service: ServiceName,
        freshness_days: int,
        limit: int,
    ) -> list[RawCandidate]:
        raise NotImplementedError

    def public_info(self) -> dict[str, object]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "access_method": self.access_method,
            "auth_required": self.auth_required,
            "restrictions": self.restrictions,
            "homepage": self.homepage,
            "status": "connected",
        }
