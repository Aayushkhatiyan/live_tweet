"""
db/database.py
───────────────
Async SQLAlchemy setup with SQLite (dev) or PostgreSQL (prod).
Stores every enriched tweet for historical analytics and CSV export.
"""

from __future__ import annotations

import os
from datetime import datetime

from loguru import logger
from sqlalchemy import (
    JSON, Boolean, Column, DateTime, Float, Integer, String, Text
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite+aiosqlite:///./data/tweets.db",
)

engine = create_async_engine(DATABASE_URL, echo=False, future=True)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class TweetRecord(Base):
    __tablename__ = "tweets"

    id = Column(String, primary_key=True, index=True)
    raw_text = Column(Text, nullable=False)
    clean_text = Column(Text, nullable=True)
    created_at = Column(String, nullable=True)
    source = Column(String, default="mock")
    country_code = Column(String(4), nullable=True, index=True)
    topic = Column(String, nullable=True)

    # Sentiment
    final_sentiment = Column(String(10), default="neutral", index=True)
    final_confidence = Column(Float, default=0.0)
    sentiment_numeric = Column(Float, default=0.0)

    # Emotions
    dominant_emotion = Column(String(20), nullable=True)
    emotion_scores = Column(JSON, nullable=True)

    # Sarcasm
    is_sarcastic = Column(Boolean, default=False)
    sarcasm_score = Column(Float, default=0.0)

    # Stage scores
    vader_compound = Column(Float, default=0.0)
    bert_score = Column(Float, default=0.0)

    # Metadata
    inference_ms = Column(Float, default=0.0)
    inserted_at = Column(DateTime, default=datetime.utcnow)


async def init_db() -> None:
    """Create all tables on startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database initialized ✓  ({})", DATABASE_URL)


async def get_db() -> AsyncSession:  # type: ignore[override]
    async with AsyncSessionLocal() as session:
        yield session  # type: ignore[misc]
