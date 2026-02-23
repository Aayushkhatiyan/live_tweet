"""
api/routes/health.py
─────────────────────
Health check, Prometheus metrics, and debug tweet injection endpoint.
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Request

from api.models.schemas import HealthSchema, InjectTweetRequest

router = APIRouter(tags=["ops"])


@router.get("/health", response_model=HealthSchema)
async def health(request: Request):
    state = request.app.state
    return HealthSchema(
        status="ok",
        tweet_count=state.tweet_count,
        uptime_seconds=round(time.time() - state.start_time, 1),
        stream_mode="mock" if state.use_mock else "live",
        active_countries=state.geo_agg.active_country_count,
    )


@router.post("/debug/inject")
async def inject_tweet(body: InjectTweetRequest, request: Request):
    """
    Inject a custom tweet into the pipeline.
    Useful for live demo: trigger sarcasm / emotion examples on the fly.
    """
    state = request.app.state
    tweet_obj = {
        "id": str(uuid.uuid4()),
        "text": body.text,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "country_code": body.country_code or "US",
        "topic": body.topic or "demo",
        "source": "injected",
    }
    await state.tweet_queue.put(tweet_obj)
    return {"status": "queued", "id": tweet_obj["id"]}
