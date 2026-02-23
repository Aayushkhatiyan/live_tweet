"""
models/vader_model.py
──────────────────────
Stage 1: VADER lexicon-based sentiment.
Sub-millisecond inference, zero GPU. Used as fast baseline + ensemble signal.
"""

from __future__ import annotations

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from loguru import logger


class VADERModel:
    """Thin VADER wrapper returning structured scores."""

    def __init__(self) -> None:
        self._analyzer = SentimentIntensityAnalyzer()
        logger.info("VADER model initialized")

    def predict(self, text: str) -> dict:
        """
        Returns:
            {
                "label":      "positive" | "negative" | "neutral",
                "score":      float in [0, 1],   # confidence
                "compound":   float in [-1, 1],  # raw VADER compound
                "pos":        float,
                "neg":        float,
                "neu":        float,
            }
        """
        scores = self._analyzer.polarity_scores(text)
        compound = scores["compound"]

        if compound >= 0.05:
            label, confidence = "positive", (compound + 1) / 2
        elif compound <= -0.05:
            label, confidence = "negative", (1 - compound) / 2
        else:
            label, confidence = "neutral", 1 - abs(compound)

        return {
            "label": label,
            "score": round(confidence, 4),
            "compound": round(compound, 4),
            "pos": scores["pos"],
            "neg": scores["neg"],
            "neu": scores["neu"],
        }
