"""
models/ensemble.py
───────────────────
Weighted confidence ensemble that merges all 4 inference stages into a
single enriched result object.

Weighting strategy:
  - VADER:        20%  (fast lexicon — useful for obvious cases)
  - DistilBERT:   50%  (best per-tweet accuracy)
  - Sarcasm gate: N/A  (acts as polarity inverter, not a weight)
  - Final label is derived from weighted average of VADER + BERT scores

Sarcasm inversion logic:
  If sarcasm_score >= SARCASM_THRESHOLD:
    flip positive ↔ negative in the final sentiment

Output schema is the canonical EnrichedTweet used by the API.
"""

from __future__ import annotations

import os
import time
from dataclasses import asdict, dataclass, field
from typing import Optional

from loguru import logger

from models.vader_model import VADERModel
from models.sentiment_model import SentimentModel
from models.emotion_model import EmotionModel
from models.sarcasm_model import SarcasmModel
from data.preprocessor import TweetPreprocessor

# ── Weights ────────────────────────────────────────────────────────────────────
VADER_WEIGHT = 0.20
BERT_WEIGHT = 0.80
SARCASM_THRESHOLD = float(os.getenv("SARCASM_THRESHOLD", "0.72"))

_POLARITY_FLIP = {"positive": "negative", "negative": "positive", "neutral": "neutral"}


@dataclass
class EnrichedTweet:
    # Raw tweet metadata
    id: str
    raw_text: str
    clean_text: Optional[str]
    created_at: Optional[str]
    country_code: Optional[str]
    topic: Optional[str]
    source: str

    # Stage 1 — VADER
    vader_label: str = "neutral"
    vader_score: float = 0.0
    vader_compound: float = 0.0

    # Stage 2 — DistilBERT
    bert_label: str = "neutral"
    bert_score: float = 0.0

    # Stage 3 — Emotion
    dominant_emotion: str = "neutral"
    emotion_scores: dict = field(default_factory=dict)

    # Stage 4 — Sarcasm
    is_sarcastic: bool = False
    sarcasm_score: float = 0.0

    # Ensemble output
    final_sentiment: str = "neutral"
    final_confidence: float = 0.0
    sentiment_numeric: float = 0.0   # −1..+1 for timeline chart

    # Performance
    inference_ms: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


class InferencePipeline:
    """
    Manages model lifecycle and orchestrates the 4-stage inference pipeline.
    All models are loaded lazily on first call.
    """

    def __init__(
        self,
        sentiment_model_id: str = "distilbert-base-uncased-finetuned-sst-2-english",
        emotion_model_id: str = "j-hartmann/emotion-english-distilroberta-base",
        sarcasm_model_id: str = "helinivan/english-sarcasm-detector",
        device: str = "cpu",
    ) -> None:
        self._preprocessor = TweetPreprocessor()
        self._vader = VADERModel()
        self._bert = SentimentModel(sentiment_model_id, device)
        self._emotion = EmotionModel(emotion_model_id, device)
        self._sarcasm = SarcasmModel(sarcasm_model_id, device)
        logger.info("InferencePipeline constructed (device={})", device)

    def run(self, tweet: dict) -> EnrichedTweet:
        """
        Full 4-stage inference on a single tweet dict.
        Returns an EnrichedTweet dataclass.
        Stages 2-4 degrade gracefully if torch/transformers are missing.
        """
        t0 = time.perf_counter()

        raw_text: str = tweet.get("text", "")
        clean_text: Optional[str] = self._preprocessor.clean(raw_text)
        inference_text = clean_text if clean_text else raw_text

        # Stage 1: VADER (always available — no torch needed)
        vader = self._vader.predict(inference_text)

        # Stage 2: DistilBERT (requires torch)
        try:
            bert = self._bert.predict(inference_text)
        except Exception as exc:
            logger.debug("BERT unavailable ({}), using VADER only.", exc)
            bert = {"label": vader["label"], "score": vader["score"]}

        # Stage 3: Emotion (requires torch)
        try:
            emotion = self._emotion.predict(inference_text)
        except Exception as exc:
            logger.debug("Emotion model unavailable: {}", exc)
            # Derive rough emotion from VADER compound
            compound = vader["compound"]
            if compound > 0.4:
                dom = "joy"
            elif compound > 0.1:
                dom = "trust"
            elif compound < -0.4:
                dom = "anger"
            elif compound < -0.1:
                dom = "sadness"
            else:
                dom = "neutral"
            scores = {e: 0.0 for e in ["joy","trust","fear","surprise","sadness","disgust","anger","anticipation"]}
            scores[dom] = round(abs(compound), 4) or 0.3
            emotion = {"dominant_emotion": dom, "scores": scores}

        # Stage 4: Sarcasm (requires torch)
        try:
            sarcasm = self._sarcasm.predict(inference_text)
        except Exception as exc:
            logger.debug("Sarcasm model unavailable: {}", exc)
            sarcasm = {"is_sarcastic": False, "sarcasm_score": 0.0}

        # ── Ensemble ──────────────────────────────────────────────────────────
        def _label_to_num(label: str) -> float:
            return {"positive": 1.0, "neutral": 0.0, "negative": -1.0}.get(label, 0.0)

        vader_num = _label_to_num(vader["label"]) * vader["score"]
        bert_num  = _label_to_num(bert["label"])  * bert["score"]
        ensemble_num = VADER_WEIGHT * vader_num + BERT_WEIGHT * bert_num

        if ensemble_num > 0.15:
            raw_label, confidence = "positive", min(ensemble_num, 1.0)
        elif ensemble_num < -0.15:
            raw_label, confidence = "negative", min(abs(ensemble_num), 1.0)
        else:
            raw_label, confidence = "neutral", 1 - abs(ensemble_num)

        if sarcasm["is_sarcastic"] and sarcasm["sarcasm_score"] >= SARCASM_THRESHOLD:
            final_label = _POLARITY_FLIP[raw_label]
            ensemble_num = -ensemble_num
            logger.debug("Sarcasm flip applied on tweet id={}", tweet.get("id"))
        else:
            final_label = raw_label

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

        return EnrichedTweet(
            id=tweet.get("id", ""),
            raw_text=raw_text,
            clean_text=clean_text,
            created_at=tweet.get("created_at"),
            country_code=tweet.get("country_code"),
            topic=tweet.get("topic"),
            source=tweet.get("source", "unknown"),
            vader_label=vader["label"],
            vader_score=vader["score"],
            vader_compound=vader["compound"],
            bert_label=bert["label"],
            bert_score=bert["score"],
            dominant_emotion=emotion["dominant_emotion"],
            emotion_scores=emotion["scores"],
            is_sarcastic=sarcasm["is_sarcastic"],
            sarcasm_score=sarcasm["sarcasm_score"],
            final_sentiment=final_label,
            final_confidence=round(confidence, 4),
            sentiment_numeric=round(ensemble_num, 4),
            inference_ms=elapsed_ms,
        )

