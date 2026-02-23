"""
api/routes/analytics.py
────────────────────────
REST endpoints for analytics data: topics, geo, timeline, alerts, and CSV export.
"""

from __future__ import annotations

import csv
import io
from collections import deque

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from loguru import logger
from sqlalchemy import select

from api.models.schemas import (
    DriftAlertSchema, GeoEntrySchema,
    TimelinePointSchema, TopicSchema,
)
from db.database import AsyncSessionLocal, TweetRecord

router = APIRouter(prefix="/analytics", tags=["analytics"])


# ── Topics ────────────────────────────────────────────────────────────────────

@router.get("/topics", response_model=list[TopicSchema])
async def get_topics(request: Request):
    state = request.app.state
    topics = state.topic_clusterer.fit()
    return state.topic_clusterer.to_dict_list(topics)


# ── Geo ───────────────────────────────────────────────────────────────────────

@router.get("/geo", response_model=list[GeoEntrySchema])
async def get_geo(request: Request):
    state = request.app.state
    return state.geo_agg.get_all()


# ── Timeline ─────────────────────────────────────────────────────────────────

@router.get("/timeline", response_model=list[TimelinePointSchema])
async def get_timeline(request: Request, limit: int = 60):
    state = request.app.state
    timeline: deque = state.timeline
    points = list(timeline)[-limit:]
    return [
        TimelinePointSchema(
            timestamp=p["timestamp"],
            avg_sentiment=p["avg_sentiment"],
            tweet_count=p["tweet_count"],
            positive_pct=p["positive_pct"],
            negative_pct=p["negative_pct"],
            neutral_pct=p["neutral_pct"],
        )
        for p in points
    ]


# ── Alerts ───────────────────────────────────────────────────────────────────

@router.get("/alerts", response_model=list[DriftAlertSchema])
async def get_alerts(request: Request, limit: int = 20):
    state = request.app.state
    return list(state.alerts)[-limit:]


# ── Summary ──────────────────────────────────────────────────────────────────

@router.get("/summary")
async def get_summary(request: Request):
    state = request.app.state
    geo = state.geo_agg.get_all()
    drift_stats = state.drift_detector.window_stats

    total = state.tweet_count or 1
    timeline = list(state.timeline)
    if timeline:
        recent_sentiment = timeline[-1]["avg_sentiment"]
    else:
        recent_sentiment = 0.0

    return {
        "total_tweets_processed": total,
        "active_countries": state.geo_agg.active_country_count,
        "recent_avg_sentiment": recent_sentiment,
        "drift_window_stats": drift_stats,
        "top_country": geo[0]["country_code"] if geo else None,
        "stream_mode": "mock" if state.use_mock else "live",
    }


# ── CSV Export ───────────────────────────────────────────────────────────────

@router.get("/export/csv")
async def export_csv():
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(TweetRecord).order_by(TweetRecord.inserted_at.desc()).limit(1000)
        )
        records = result.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "id", "created_at", "source", "country_code", "topic",
        "raw_text", "clean_text", "final_sentiment", "final_confidence",
        "sentiment_numeric", "dominant_emotion", "is_sarcastic",
        "sarcasm_score", "vader_compound", "bert_score", "inference_ms",
    ])
    for r in records:
        writer.writerow([
            r.id, r.created_at, r.source, r.country_code, r.topic,
            r.raw_text, r.clean_text, r.final_sentiment, r.final_confidence,
            r.sentiment_numeric, r.dominant_emotion, r.is_sarcastic,
            r.sarcasm_score, r.vader_compound, r.bert_score, r.inference_ms,
        ])

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=tweets_export.csv"},
    )
