"""
api/models/schemas.py
──────────────────────
Pydantic v2 schemas for all API request/response contracts.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class EmotionScores(BaseModel):
    joy: float = 0.0
    trust: float = 0.0
    fear: float = 0.0
    surprise: float = 0.0
    sadness: float = 0.0
    disgust: float = 0.0
    anger: float = 0.0
    anticipation: float = 0.0


class EnrichedTweetSchema(BaseModel):
    id: str
    raw_text: str
    clean_text: Optional[str] = None
    created_at: Optional[str] = None
    country_code: Optional[str] = None
    topic: Optional[str] = None
    source: str = "mock"

    vader_label: str
    vader_score: float
    vader_compound: float

    bert_label: str
    bert_score: float

    dominant_emotion: str
    emotion_scores: EmotionScores

    is_sarcastic: bool
    sarcasm_score: float

    final_sentiment: str
    final_confidence: float
    sentiment_numeric: float
    inference_ms: float


class TopicSchema(BaseModel):
    topic_id: int
    label: str
    keywords: list[str]
    tweet_count: int
    avg_sentiment: float
    dominant_emotion: str


class GeoEntrySchema(BaseModel):
    country_code: str
    avg_sentiment: float
    tweet_count: int
    dominant_emotion: str
    breakdown: dict[str, int]


class DriftAlertSchema(BaseModel):
    timestamp: str
    z_score: float
    direction: str
    mean_before: float
    mean_after: float
    message: str


class TimelinePointSchema(BaseModel):
    timestamp: str
    avg_sentiment: float
    tweet_count: int
    positive_pct: float
    negative_pct: float
    neutral_pct: float


class HealthSchema(BaseModel):
    status: str
    tweet_count: int
    uptime_seconds: float
    stream_mode: str
    active_countries: int


class InjectTweetRequest(BaseModel):
    text: str = Field(..., min_length=5, max_length=280)
    country_code: Optional[str] = None
    topic: Optional[str] = None
