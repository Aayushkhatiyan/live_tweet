"""
api/routes/stream.py
─────────────────────
WebSocket broadcaster — the real-time heart of the dashboard.

Architecture:
  - A background asyncio task runs the tweet ingestion + inference pipeline
  - Each enriched tweet is broadcast to ALL connected WebSocket clients
  - Drift alerts are embedded in the stream as a special event type
  - Clients that disconnect are gracefully removed from the set

Protocol (JSON frames sent to client):
  { "type": "tweet",  "data": EnrichedTweet }
  { "type": "alert",  "data": DriftAlert }
  { "type": "ping",   "data": {"ts": iso_timestamp} }
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Set

import orjson
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from api.models.schemas import EnrichedTweetSchema
from db.database import AsyncSessionLocal, TweetRecord

router = APIRouter()

# ── Shared application state (injected via app.state in main.py) ──────────────
# These are populated in main.py lifespan:
#   app.state.tweet_queue        asyncio.Queue
#   app.state.pipeline           InferencePipeline
#   app.state.geo_agg            GeoAggregator
#   app.state.drift_detector     DriftDetector
#   app.state.topic_clusterer    TopicClusterer
#   app.state.connected_clients  Set[WebSocket]
#   app.state.tweet_count        int
#   app.state.start_time         float
#   app.state.alerts             list[dict]
#   app.state.timeline           deque[dict]


@router.websocket("/ws/live")
async def websocket_live(websocket: WebSocket) -> None:
    """
    WebSocket endpoint. Each client connection receives a push of every
    enriched tweet processed by the pipeline in real time.
    """
    await websocket.accept()
    client_id = str(uuid.uuid4())[:8]
    logger.info("WS client connected: {}", client_id)

    app = websocket.app
    clients: Set[WebSocket] = app.state.connected_clients
    clients.add(websocket)

    try:
        while True:
            # Keep connection alive; actual data is pushed by the broadcaster task
            await asyncio.sleep(15)
            await websocket.send_bytes(
                orjson.dumps({"type": "ping", "data": {"ts": datetime.now(timezone.utc).isoformat()}})
            )
    except WebSocketDisconnect:
        logger.info("WS client disconnected: {}", client_id)
    finally:
        clients.discard(websocket)


async def broadcast_worker(app) -> None:
    """
    Long-running background coroutine.
    Consumes from tweet_queue → runs inference → broadcasts to all WS clients
    → persists to DB → feeds analytics modules.
    """
    queue: asyncio.Queue = app.state.tweet_queue
    pipeline = app.state.pipeline
    geo_agg = app.state.geo_agg
    drift_det = app.state.drift_detector
    clusterer = app.state.topic_clusterer

    logger.info("Broadcast worker started")

    while True:
        try:
            raw_tweet: dict = await asyncio.wait_for(queue.get(), timeout=1.0)
        except asyncio.TimeoutError:
            continue

        # Run 4-stage inference (CPU-bound, but fast enough for asyncio in demo)
        try:
            enriched = await asyncio.get_event_loop().run_in_executor(
                None, pipeline.run, raw_tweet
            )
        except Exception as exc:
            logger.error("Pipeline error: {}", exc)
            continue

        enriched_dict = enriched.to_dict()

        # Feed analytics modules
        geo_agg.add(
            enriched.country_code or "XX",
            enriched.sentiment_numeric,
            enriched.final_sentiment,
            enriched.dominant_emotion,
        )
        drift_alert = drift_det.update(enriched.sentiment_numeric)
        clusterer.add(enriched_dict)

        app.state.tweet_count += 1

        # Persist to DB (non-blocking)
        asyncio.create_task(_persist(enriched_dict))

        # Build timeline point
        _update_timeline(app, enriched_dict)

        # Broadcast tweet to all connected WS clients
        payload = orjson.dumps({"type": "tweet", "data": enriched_dict})
        await _broadcast(app.state.connected_clients, payload)

        # Broadcast drift alert if triggered
        if drift_alert:
            alert_dict = {
                "timestamp": drift_alert.timestamp,
                "z_score": drift_alert.z_score,
                "direction": drift_alert.direction,
                "mean_before": drift_alert.mean_before,
                "mean_after": drift_alert.mean_after,
                "message": drift_alert.message,
            }
            app.state.alerts.append(alert_dict)
            if len(app.state.alerts) > 50:
                app.state.alerts.pop(0)
            alert_payload = orjson.dumps({"type": "alert", "data": alert_dict})
            await _broadcast(app.state.connected_clients, alert_payload)


async def _broadcast(clients: Set[WebSocket], payload: bytes) -> None:
    text = payload.decode('utf-8')
    dead: list[WebSocket] = []
    for ws in list(clients):
        try:
            await ws.send_text(text)
        except Exception:
            dead.append(ws)
    for ws in dead:
        clients.discard(ws)


async def _persist(enriched_dict: dict) -> None:
    try:
        async with AsyncSessionLocal() as session:
            record = TweetRecord(
                id=enriched_dict["id"],
                raw_text=enriched_dict["raw_text"],
                clean_text=enriched_dict.get("clean_text"),
                created_at=enriched_dict.get("created_at"),
                source=enriched_dict.get("source", "mock"),
                country_code=enriched_dict.get("country_code"),
                topic=enriched_dict.get("topic"),
                final_sentiment=enriched_dict.get("final_sentiment", "neutral"),
                final_confidence=enriched_dict.get("final_confidence", 0.0),
                sentiment_numeric=enriched_dict.get("sentiment_numeric", 0.0),
                dominant_emotion=enriched_dict.get("dominant_emotion"),
                emotion_scores=enriched_dict.get("emotion_scores", {}),
                is_sarcastic=enriched_dict.get("is_sarcastic", False),
                sarcasm_score=enriched_dict.get("sarcasm_score", 0.0),
                vader_compound=enriched_dict.get("vader_compound", 0.0),
                bert_score=enriched_dict.get("bert_score", 0.0),
                inference_ms=enriched_dict.get("inference_ms", 0.0),
            )
            session.add(record)
            await session.commit()
    except Exception as exc:
        logger.warning("DB persist error: {}", exc)


def _update_timeline(app, enriched_dict: dict) -> None:
    from datetime import datetime, timezone
    ts = datetime.now(timezone.utc).isoformat()
    timeline = app.state.timeline

    # Rolling 60-point timeline (one point per tweet group)
    # Aggregate into buckets of ~10 tweets
    BUCKET_SIZE = 10
    if timeline and app.state.tweet_count % BUCKET_SIZE != 0:
        # Update the current bucket
        current = timeline[-1]
        n = current["tweet_count"] + 1
        current["avg_sentiment"] = round(
            (current["avg_sentiment"] * (n - 1) + enriched_dict["sentiment_numeric"]) / n, 4
        )
        current["tweet_count"] = n
        s = enriched_dict["final_sentiment"]
        current[f"{s}_count"] = current.get(f"{s}_count", 0) + 1
        current["positive_pct"] = round(current.get("positive_count", 0) / n * 100, 1)
        current["negative_pct"] = round(current.get("negative_count", 0) / n * 100, 1)
        current["neutral_pct"] = round(current.get("neutral_count", 0) / n * 100, 1)
    else:
        s = enriched_dict["final_sentiment"]
        timeline.append({
            "timestamp": ts,
            "avg_sentiment": enriched_dict["sentiment_numeric"],
            "tweet_count": 1,
            "positive_count": 1 if s == "positive" else 0,
            "negative_count": 1 if s == "negative" else 0,
            "neutral_count": 1 if s == "neutral" else 0,
            "positive_pct": 100.0 if s == "positive" else 0.0,
            "negative_pct": 100.0 if s == "negative" else 0.0,
            "neutral_pct": 100.0 if s == "neutral" else 0.0,
        })
