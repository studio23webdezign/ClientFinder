from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

ServiceName = Literal["graphic", "web", "ai"]


class DiscoverRequest(BaseModel):
    services: list[ServiceName] = Field(
        default_factory=lambda: ["graphic", "web", "ai"],
        max_length=3,
    )
    region: Literal["south-africa-remote", "global"] = "south-africa-remote"
    freshness_days: int = Field(default=14, ge=1, le=30)
    limit_per_source: int = Field(default=8, ge=1, le=15)


class RawCandidate(BaseModel):
    source_id: str
    source_name: str
    service_hint: str | None = None
    title: str
    text: str = ""
    url: str
    published_at: datetime | None = None
    author: str | None = None
    profile_url: str | None = None


class Lead(BaseModel):
    id: str
    title: str
    excerpt: str
    source_id: str
    source_name: str
    original_url: str
    published_at: datetime | None
    discovered_at: datetime
    author: str | None = None
    profile_url: str | None = None
    service: str
    requirements: list[str] = Field(default_factory=list)
    location: str | None = None
    budget: str | None = None
    intent: Literal["HOT", "WARM", "POTENTIAL", "LOW"]
    relevance_score: int
    freshness_score: int
    confidence: int
    reasons: list[str] = Field(default_factory=list)

    @classmethod
    def from_candidate(cls, **values: object) -> "Lead":
        values.setdefault("discovered_at", datetime.now(timezone.utc))
        return cls(**values)  # type: ignore[arg-type]
