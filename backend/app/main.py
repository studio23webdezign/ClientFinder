from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.facebook_routes import router as facebook_router


app = FastAPI(
    title="ClientFinder Facebook Discovery",
    description="Stateless, headless discovery of public Facebook business-page contact details.",
    version="0.2.0",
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


@app.get("/api/health", tags=["system"])
async def health() -> dict[str, object]:
    return {"status": "ok", "service": "clientfinder-api", "version": app.version}


static_dir = Path(os.getenv("CLIENTFINDER_STATIC_DIR", "/app/frontend"))
if static_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="frontend")
