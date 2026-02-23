"""
analytics/topic_clustering.py
───────────────────────────────
Real-time BERTopic topic clustering over a sliding tweet window.

Every TOPIC_WINDOW_SECONDS, fits/updates a BERTopic model on the accumulated
tweet buffer and returns the top-N topics with their representative keywords
and sentiment breakdown.

This differentiates the system by answering: "What are people angry/happy ABOUT?"
not just "Are people angry/happy?"
"""

from __future__ import annotations

import asyncio
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Optional

from loguru import logger


@dataclass
class TopicResult:
    topic_id: int
    label: str
    keywords: list[str]
    tweet_count: int
    avg_sentiment: float
    dominant_emotion: str


class TopicClusterer:
    """
    BERTopic wrapper with online buffering.
    Lazy-imports BERTopic to allow import without optional deps.
    """

    def __init__(
        self,
        window_size: int = 100,
        top_n_topics: int = 5,
        min_topic_size: int = 3,
    ) -> None:
        self._buffer: Deque[dict] = deque(maxlen=window_size)
        self._top_n = top_n_topics
        self._min_topic_size = min_topic_size
        self._last_result: list[TopicResult] = []
        self._model: Optional[object] = None
        self._last_fit_time: float = 0

    def _load_model(self) -> None:
        if self._model is not None:
            return
        try:
            from bertopic import BERTopic
            from sklearn.feature_extraction.text import CountVectorizer

            vectorizer = CountVectorizer(
                ngram_range=(1, 2),
                stop_words="english",
                max_features=1000,
            )
            self._model = BERTopic(
                vectorizer_model=vectorizer,
                min_topic_size=self._min_topic_size,
                nr_topics=self._top_n + 1,  # +1 for outlier topic −1
                verbose=False,
                calculate_probabilities=False,
            )
            logger.info("BERTopic model initialized ✓")
        except ImportError:
            logger.warning("BERTopic not installed — topic clustering disabled")
            self._model = "disabled"

    def add(self, enriched: dict) -> None:
        """Buffer an enriched tweet for next clustering run."""
        clean = enriched.get("clean_text") or enriched.get("raw_text", "")
        if clean:
            self._buffer.append({
                "text": clean,
                "sentiment_numeric": enriched.get("sentiment_numeric", 0.0),
                "dominant_emotion": enriched.get("dominant_emotion", "neutral"),
            })

    def fit(self) -> list[TopicResult]:
        """
        Run BERTopic on current buffer.
        Returns top-N topics with sentiment breakdown.
        Safe to call even with insufficient data; returns cached results.
        """
        self._load_model()
        if self._model == "disabled":
            return self._fallback_topics()

        if len(self._buffer) < max(self._min_topic_size * 3, 15):
            logger.debug("Buffer too small ({}) for clustering", len(self._buffer))
            return self._last_result

        docs = [item["text"] for item in self._buffer]
        try:
            from bertopic import BERTopic
            t0 = time.perf_counter()
            topics, _ = self._model.fit_transform(docs)  # type: ignore[union-attr]
            elapsed = int((time.perf_counter() - t0) * 1000)

            topic_info = self._model.get_topic_info()  # type: ignore[union-attr]
            results: list[TopicResult] = []

            for _, row in topic_info.iterrows():
                tid = row["Topic"]
                if tid == -1:              # BERTopic outlier cluster
                    continue
                if len(results) >= self._top_n:
                    break

                # Get top 5 keywords for this topic
                topic_words = self._model.get_topic(tid)  # type: ignore[union-attr]
                keywords = [w for w, _ in topic_words[:5]] if topic_words else []

                # Gather sentiment info for tweets in this topic
                topic_indices = [i for i, t in enumerate(topics) if t == tid]
                sentiments = [self._buffer[i]["sentiment_numeric"] for i in topic_indices if i < len(self._buffer)]
                emotions = [self._buffer[i]["dominant_emotion"] for i in topic_indices if i < len(self._buffer)]

                avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0.0
                dominant_emotion = max(set(emotions), key=emotions.count) if emotions else "neutral"

                results.append(TopicResult(
                    topic_id=tid,
                    label=" & ".join(keywords[:3]),
                    keywords=keywords,
                    tweet_count=len(topic_indices),
                    avg_sentiment=round(avg_sentiment, 4),
                    dominant_emotion=dominant_emotion,
                ))

            self._last_result = results
            logger.info("BERTopic fit: {} topics in {}ms", len(results), elapsed)
            self._last_fit_time = time.time()
        except Exception as exc:
            logger.warning("BERTopic fit failed: {}. Using fallback.", exc)
            return self._fallback_topics()

        return results

    def _fallback_topics(self) -> list[TopicResult]:
        """Keyword-frequency fallback when BERTopic is unavailable."""
        from collections import Counter
        import re

        STOPWORDS = {
            "the", "a", "an", "is", "it", "in", "to", "of", "and", "or",
            "i", "my", "me", "this", "that", "have", "just", "so", "for",
            "are", "was", "be", "on", "at", "with", "we", "they", "you",
        }
        word_sentiments: dict[str, list[float]] = {}
        for item in self._buffer:
            words = re.findall(r"\b[a-z]{4,}\b", item["text"].lower())
            filtered = [w for w in words if w not in STOPWORDS]
            for w in set(filtered):
                word_sentiments.setdefault(w, []).append(item["sentiment_numeric"])

        # Pick top-N words by frequency
        freq = Counter({w: len(v) for w, v in word_sentiments.items()})
        results = []
        for i, (word, count) in enumerate(freq.most_common(self._top_n)):
            avg_s = sum(word_sentiments[word]) / len(word_sentiments[word])
            results.append(TopicResult(
                topic_id=i,
                label=word,
                keywords=[word],
                tweet_count=count,
                avg_sentiment=round(avg_s, 4),
                dominant_emotion="neutral",
            ))
        self._last_result = results
        return results

    def get_cached(self) -> list[TopicResult]:
        return self._last_result

    def to_dict_list(self, topics: list[TopicResult]) -> list[dict]:
        return [
            {
                "topic_id": t.topic_id,
                "label": t.label,
                "keywords": t.keywords,
                "tweet_count": t.tweet_count,
                "avg_sentiment": t.avg_sentiment,
                "dominant_emotion": t.dominant_emotion,
            }
            for t in topics
        ]
