"""
api/main.py
────────────
FastAPI application entrypoint.

Lifespan startup:
  1. Initialize SQLite database
  2. Build InferencePipeline (model lazy-loaded on first tweet)
  3. Initialize analytics singletons (geo, drift, topic)
  4. Start tweet collection in background task
  5. Start broadcast worker in background task

All state is on app.state so routes can access it without global variables.
"""

from __future__ import annotations

import asyncio
import os
import time
from collections import deque
from contextlib import asynccontextmanager
from typing import Set

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from analytics.drift_detector import DriftDetector
from analytics.geo_aggregator import GeoAggregator
from analytics.topic_clustering import TopicClusterer
from api.routes import analytics as analytics_routes
from api.routes import health as health_routes
from api.routes.stream import broadcast_worker, router as stream_router
from data.collector import start_collection
from db.database import init_db
from models.ensemble import InferencePipeline


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle manager."""

    # ── Startup ────────────────────────────────────────────────────────────
    logger.info("═══ SIC Live Sentiment Analysis — Starting Up ═══")

    await init_db()

    # Shared state
    app.state.tweet_queue: asyncio.Queue = asyncio.Queue(maxsize=500)
    app.state.connected_clients: Set = set()
    app.state.tweet_count: int = 0
    app.state.start_time: float = time.time()
    app.state.alerts: list = []
    app.state.timeline: deque = deque(maxlen=120)
    app.state.use_mock: bool = os.getenv("USE_MOCK_STREAM", "true").lower() == "true"

    # ML pipeline (models lazy-loaded on first tweet)
    app.state.pipeline = InferencePipeline(
        sentiment_model_id=os.getenv("SENTIMENT_MODEL_ID", "distilbert-base-uncased-finetuned-sst-2-english"),
        emotion_model_id=os.getenv("EMOTION_MODEL_ID", "j-hartmann/emotion-english-distilroberta-base"),
        sarcasm_model_id=os.getenv("SARCASM_MODEL_ID", "helinivan/english-sarcasm-detector"),
        device=os.getenv("MODEL_DEVICE", "cpu"),
    )

    # Analytics singletons
    app.state.geo_agg = GeoAggregator()
    app.state.drift_detector = DriftDetector(
        threshold=float(os.getenv("DRIFT_THRESHOLD", "2.5"))
    )
    app.state.topic_clusterer = TopicClusterer()

    # Background tasks
    collector_task = asyncio.create_task(
        start_collection(app.state.tweet_queue),
        name="tweet_collector",
    )
    broadcaster_task = asyncio.create_task(
        broadcast_worker(app),
        name="broadcast_worker",
    )

    logger.info("All services started ✓")
    yield  # === Application is running ===

    # ── Shutdown ──────────────────────────────────────────────────────────
    logger.info("Shutting down...")
    collector_task.cancel()
    broadcaster_task.cancel()
    await asyncio.gather(collector_task, broadcaster_task, return_exceptions=True)
    logger.info("Cleanup complete. Goodbye.")


# ── App Factory ────────────────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title="SIC Live Tweet Sentiment Analysis",
        description=(
            "Real-time multi-dimensional sentiment intelligence platform.\n\n"
            "Features: 8-class emotion, sarcasm detection, geo heatmap, "
            "BERTopic clustering, temporal drift alerting."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS — allow frontend dev server
    origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Middleware to inject request.app ─────────────────────────────────────
    # Routes that need state access use request.app.state

    # ── Routers ──────────────────────────────────────────────────────────────
    app.include_router(stream_router)
    app.include_router(analytics_routes.router)
    app.include_router(health_routes.router)

    # Fix: analytics and health routes need `request` — patch them
    _patch_routes(app)

    return app


def _patch_routes(app: FastAPI) -> None:
    """
    Re-register analytics and health routes so they receive `request: Request`.
    FastAPI injects Request automatically when the param is typed as such.
    This is handled via dependency injection in the route files directly.
    No extra patching needed — FastAPI handles `request: Request` natively.
    """
    pass


app = create_app()


# ── Root ──────────────────────────────────────────────────────────────────────

@app.get("/", tags=["root"])
async def root():
    return {
        "project": "SIC Live Tweet Sentiment Analysis",
        "version": "1.0.0",
        "docs": "/docs",
        "websocket": "ws://localhost:8000/ws/live",
    }
