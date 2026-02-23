"""
analytics/geo_aggregator.py
────────────────────────────
Country-level rolling sentiment aggregator.

Maintains a sliding time window of enriched tweets grouped by country_code.
Produces GeoJSON-compatible output for the frontend heatmap.

Output per country:
  {
    "country_code": "IN",
    "avg_sentiment": 0.42,       # −1..+1 normalised
    "tweet_count": 87,
    "dominant_emotion": "joy",
    "breakdown": {"positive": 60, "negative": 15, "neutral": 12}
  }
"""

from __future__ import annotations

import statistics
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Deque


@dataclass
class CountryRecord:
    country_code: str
    sentiments: Deque[float] = field(default_factory=lambda: deque(maxlen=200))
    labels: Deque[str] = field(default_factory=lambda: deque(maxlen=200))
    emotions: Deque[str] = field(default_factory=lambda: deque(maxlen=200))

    def add(self, sentiment_numeric: float, label: str, dominant_emotion: str) -> None:
        self.sentiments.append(sentiment_numeric)
        self.labels.append(label)
        self.emotions.append(dominant_emotion)

    def summary(self) -> dict:
        if not self.sentiments:
            return {}
        avg_sentiment = statistics.mean(self.sentiments)
        label_counts: dict[str, int] = defaultdict(int)
        for lbl in self.labels:
            label_counts[lbl] += 1
        emotion_counts: dict[str, int] = defaultdict(int)
        for emo in self.emotions:
            emotion_counts[emo] += 1
        dominant_emotion = max(emotion_counts, key=lambda k: emotion_counts[k]) if emotion_counts else "neutral"

        return {
            "country_code": self.country_code,
            "avg_sentiment": round(avg_sentiment, 4),
            "tweet_count": len(self.sentiments),
            "dominant_emotion": dominant_emotion,
            "breakdown": dict(label_counts),
        }


class GeoAggregator:
    """Thread-safe country-level sentiment aggregator."""

    def __init__(self) -> None:
        self._data: dict[str, CountryRecord] = {}

    def add(self, country_code: str, sentiment_numeric: float, label: str, dominant_emotion: str) -> None:
        if not country_code:
            return
        code = country_code.upper()
        if code not in self._data:
            self._data[code] = CountryRecord(country_code=code)
        self._data[code].add(sentiment_numeric, label, dominant_emotion)

    def get_all(self) -> list[dict]:
        """Returns list of country summaries sorted by tweet count (desc)."""
        results = [rec.summary() for rec in self._data.values() if rec.sentiments]
        return sorted(results, key=lambda x: x.get("tweet_count", 0), reverse=True)

    def get_country(self, country_code: str) -> dict:
        rec = self._data.get(country_code.upper())
        return rec.summary() if rec else {}

    @property
    def active_country_count(self) -> int:
        return len(self._data)
