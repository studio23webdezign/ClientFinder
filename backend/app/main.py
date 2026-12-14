from __future__ import annotations

import asyncio
import json
import logging
import os
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.models import DiscoverRequest, RawCandidate
from app.facebook_routes import router as facebook_router
from app.scoring import candidate_fingerprint, classify, normalise_url
from app.sources import SOURCES
from app.sources.base import SourceAdapter

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("clientfinder")

@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await asyncio.gather(*(source.close() for source in SOURCES), return_exceptions=True)


app = FastAPI(
    title="ClientFinder Discovery API",
    description="Manual, stateless discovery across permitted public sources.",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(facebook_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CLIENTFINDER_CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000",
        ).split(",")
        if origin.strip()
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Accept", "Content-Type"],
)

MAX_CONCURRENT_REQUESTS = 4


@app.get("/api/health", tags=["system"])
async def health() -> dict[str, object]:
    return {"status": "ok", "service": "clientfinder-api", "version": app.version}


@app.get("/api/v1/sources", tags=["sources"])
async def list_sources() -> dict[str, object]:
    return {
        "count": len(SOURCES),
        "sources": [source.public_info() for source in SOURCES],
    }


def _event(payload: dict[str, object]) -> str:
    return "data: " + json.dumps(payload, ensure_ascii=False, default=str) + "\n\n"


async def _search_one(
    semaphore: asyncio.Semaphore,
    source: SourceAdapter,
    service: str,
    request: DiscoverRequest,
) -> tuple[str, str, list[RawCandidate], str | None]:
    async with semaphore:
        try:
            candidates = await source.search(
                service,  # type: ignore[arg-type]
                request.freshness_days,
                request.limit_per_source,
            )
            return source.id, service, candidates, None
        except Exception as exc:
            logger.warning("Source %s failed for %s: %s", source.id, service, exc)
            message = "Rate limited by source" if "429" in str(exc) else "Source request failed"
            return source.id, service, [], message


async def _discovery_events(request: DiscoverRequest) -> AsyncIterator[str]:
    services = request.services or ["graphic", "web", "ai"]
    tasks_total = len(SOURCES) * len(services)
    logger.info("Starting user-triggered search: services=%s region=%s", services, request.region)

    yield _event({
        "type": "started",
        "total_tasks": tasks_total,
        "source_count": len(SOURCES),
        "services": services,
        "message": "Search started. Checking connected public sources.",
    })

    semaphore = asyncio.Semaphore(MAX_CONCURRENT_REQUESTS)
    tasks = [
        asyncio.create_task(_search_one(semaphore, source, service, request))
        for source in SOURCES
        for service in services
    ]

    seen_urls: set[str] = set()
    seen_fingerprints: set[str] = set()
    status_counts: Counter[str] = Counter()
    results = 0
    duplicates = 0
    completed = 0

    try:
        for task in asyncio.as_completed(tasks):
            source_id, service, candidates, error = await task
            completed += 1
            if error:
                status_counts[source_id + ":failed"] += 1
                yield _event({
                    "type": "source_progress",
                    "source_id": source_id,
                    "service": service,
                    "status": "failed",
                    "completed": completed,
                    "total": tasks_total,
                    "message": error,
                })
                continue

            new_from_task = 0
            for candidate in candidates:
                lead = classify(candidate, request.freshness_days, request.region)
                if lead is None:
                    continue
                canonical = normalise_url(candidate.url)
                fingerprint = candidate_fingerprint(candidate)
                if canonical in seen_urls or fingerprint in seen_fingerprints:
                    duplicates += 1
                    continue
                seen_urls.add(canonical)
                seen_fingerprints.add(fingerprint)
                new_from_task += 1
                results += 1
                yield _event({"type": "lead", "lead": lead.model_dump(mode="json")})

            status_counts[source_id + ":ok"] += 1
            yield _event({
                "type": "source_progress",
                "source_id": source_id,
                "service": service,
                "status": "complete",
                "completed": completed,
                "total": tasks_total,
                "candidates": len(candidates),
                "qualified": new_from_task,
            })

        yield _event({
            "type": "complete",
            "completed_tasks": completed,
            "total_tasks": tasks_total,
            "results": results,
            "duplicates_removed": duplicates,
            "sources_succeeded": sum(value for key, value in status_counts.items() if key.endswith(":ok")),
            "sources_failed": sum(value for key, value in status_counts.items() if key.endswith(":failed")),
            "message": "Search finished. Results are held only in this browser session.",
        })
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


@app.post("/api/v1/discover", tags=["discovery"])
async def discover(request: DiscoverRequest) -> StreamingResponse:
    return StreamingResponse(
        _discovery_events(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


static_dir = Path(os.getenv("CLIENTFINDER_STATIC_DIR", "/app/frontend"))
if static_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="frontend")
