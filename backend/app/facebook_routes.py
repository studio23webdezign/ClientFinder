from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import asdict
from typing import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.facebook_discovery import (
    DiscoveryConfig,
    discover_facebook_businesses,
    render_txt,
)

logger = logging.getLogger("clientfinder.facebook")
router = APIRouter(prefix="/api/v1", tags=["facebook-discovery"])


class FacebookDiscoverRequest(BaseModel):
    search_term: str = Field(min_length=2, max_length=120)
    pages_per_minute: int = Field(default=3, ge=1, le=6)
    google_pages: int = Field(default=2, ge=1, le=5)
    max_facebook_pages: int = Field(default=8, ge=1, le=30)


def _event(payload: dict[str, object]) -> str:
    return "data: " + json.dumps(payload, ensure_ascii=False, default=str) + "\n\n"


async def _facebook_events(request: FacebookDiscoverRequest) -> AsyncIterator[str]:
    queue: asyncio.Queue[dict[str, object] | None] = asyncio.Queue()
    config = DiscoveryConfig(
        pages_per_minute=request.pages_per_minute,
        google_pages=request.google_pages,
        max_facebook_pages=request.max_facebook_pages,
    )

    async def progress(stage: str, completed: int, total: int) -> None:
        await queue.put({
            "type": "progress",
            "stage": stage,
            "completed": completed,
            "total": total,
        })

    async def worker() -> None:
        try:
            contacts = await discover_facebook_businesses(
                request.search_term,
                config=config,
                on_progress=progress,
            )
            await queue.put({
                "type": "complete",
                "count": len(contacts),
                "results": [asdict(item) for item in contacts],
                "txt": render_txt(contacts),
                "message": "Discovery completed. Results are held in memory only.",
            })
        except Exception as exc:
            logger.exception("Facebook discovery failed")
            await queue.put({
                "type": "error",
                "message": str(exc)[:300],
            })
        finally:
            await queue.put(None)

    task = asyncio.create_task(worker())
    yield _event({
        "type": "started",
        "search_term": request.search_term,
        "pages_per_minute": request.pages_per_minute,
        "message": "Silent sequential discovery started.",
    })
    try:
        while True:
            item = await queue.get()
            if item is None:
                break
            yield _event(item)
    finally:
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)


@router.post("/facebook-discover")
async def facebook_discover(request: FacebookDiscoverRequest) -> StreamingResponse:
    return StreamingResponse(
        _facebook_events(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
