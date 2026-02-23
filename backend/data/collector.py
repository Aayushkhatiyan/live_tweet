"""
data/collector.py
──────────────────
Twitter v2 Filtered Stream collector.

In mock mode (default): uses mock_stream — no aiohttp / tweepy.asynchronous needed.
In live mode: lazily imports tweepy.asynchronous only when USE_MOCK_STREAM=false.
"""

from __future__ import annotations

import asyncio
import os
from typing import Any

from loguru import logger

from data.mock_stream import mock_stream


async def start_collection(queue: asyncio.Queue) -> None:
    """
    Entry point called by the FastAPI lifespan.
    Routes to mock or live collector based on USE_MOCK_STREAM env var.
    """
    use_mock = os.getenv("USE_MOCK_STREAM", "true").lower() == "true"
    delay_ms = int(os.getenv("MOCK_STREAM_DELAY_MS", "800"))

    if use_mock:
        logger.info("USE_MOCK_STREAM=true → starting offline replay mode")
        await mock_stream(queue, delay_ms=delay_ms)
        return

    # ── Live mode: import tweepy.asynchronous lazily ──────────────────────
    try:
        import tweepy
        import tweepy.asynchronous
    except (ImportError, Exception) as e:
        logger.error("tweepy.asynchronous unavailable ({}). Install aiohttp: pip install aiohttp async-lru", e)
        logger.warning("Falling back to mock stream.")
        await mock_stream(queue, delay_ms=delay_ms)
        return

    bearer_token = os.getenv("TWITTER_BEARER_TOKEN", "")
    if not bearer_token:
        logger.error("TWITTER_BEARER_TOKEN not set. Falling back to mock stream.")
        await mock_stream(queue, delay_ms=delay_ms)
        return

    class _TweetCollector(tweepy.asynchronous.AsyncStreamingClient):
        def __init__(self, bearer_token: str, queue: asyncio.Queue, **kwargs: Any):
            super().__init__(bearer_token, **kwargs)
            self._queue = queue

        async def on_tweet(self, tweet: tweepy.Tweet) -> None:
            tweet_obj = {
                "id": str(tweet.id),
                "text": tweet.text,
                "created_at": tweet.created_at.isoformat() if tweet.created_at else None,
                "country_code": None,
                "topic": None,
                "source": "live",
            }
            await self._queue.put(tweet_obj)

        async def on_errors(self, errors: list[dict]) -> None:
            logger.error("Stream errors: {}", errors)

        async def on_closed(self, response: Any) -> None:
            logger.warning("Stream closed. Response: {}", response)

    rules_query = os.getenv("TWITTER_STREAM_RULES", "lang:en")
    client = _TweetCollector(bearer_token, queue, wait_on_rate_limit=True)

    existing = await client.get_rules()
    if existing.data:
        ids = [r.id for r in existing.data]
        await client.delete_rules(ids)

    await client.add_rules(tweepy.StreamRule(rules_query))
    logger.info("Twitter stream rule set: '{}'", rules_query)

    await client.filter(
        tweet_fields=["created_at", "geo", "lang"],
        expansions=["geo.place_id"],
        place_fields=["country_code"],
    )
