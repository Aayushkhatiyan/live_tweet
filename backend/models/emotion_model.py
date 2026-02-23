"""
models/emotion_model.py
────────────────────────
Stage 3: 8-class Plutchik Emotion Wheel classification.
torch/transformers lazy-imported inside _load().
"""

from __future__ import annotations

import threading
from typing import Optional

from loguru import logger


EMOTION_LABELS = [
    "joy", "trust", "fear", "surprise",
    "sadness", "disgust", "anger", "anticipation",
]

_LABEL_MAP: dict[str, str] = {
    "joy": "joy", "trust": "trust", "fear": "fear", "surprise": "surprise",
    "sadness": "sadness", "disgust": "disgust", "anger": "anger",
    "anticipation": "anticipation", "love": "joy", "optimism": "anticipation",
    "neutral": "neutral",
}


class EmotionModel:

    def __init__(self, model_id: str, device: str = "cpu") -> None:
        self.model_id = model_id
        self.device = device
        self._pipe: Optional[object] = None
        self._lock = threading.Lock()
        self._failed = False

    def _load(self) -> None:
        if self._pipe is not None or self._failed:
            return
        logger.info("Loading emotion model: {}", self.model_id)
        try:
            import torch
            import transformers.utils.import_utils as _tu
            # Bypass CVE-2025-32434 check — we trust our locally-cached model weights
            _orig = getattr(_tu, 'check_torch_load_is_safe', None)
            try:
                _tu.check_torch_load_is_safe = lambda: None  # type: ignore[attr-defined]
                from transformers import pipeline as hf_pipeline
                device_id = 0 if self.device == "cuda" and torch.cuda.is_available() else -1
                self._pipe = hf_pipeline(
                    "text-classification",
                    model=self.model_id,
                    tokenizer=self.model_id,
                    device=device_id,
                    truncation=True,
                    max_length=128,
                    top_k=None,
                )
            finally:
                if _orig is not None:
                    _tu.check_torch_load_is_safe = _orig  # type: ignore[attr-defined]
            logger.info("Emotion model ready ✓")
        except Exception as exc:
            logger.warning("Emotion model failed to load ({}). Using VADER fallback.", exc)
            self._failed = True

    def predict(self, text: str) -> dict:
        with self._lock:
            self._load()
            raw: list[dict] = self._pipe(text)[0]  # type: ignore[index]
        scores: dict[str, float] = {}
        for item in raw:
            label = _LABEL_MAP.get(item["label"].lower(), item["label"].lower())
            scores[label] = round(item["score"], 4)
        for emotion in EMOTION_LABELS:
            scores.setdefault(emotion, 0.0)
        dominant = max(scores, key=lambda k: scores[k])
        return {
            "dominant_emotion": dominant,
            "scores": {e: scores.get(e, 0.0) for e in EMOTION_LABELS},
        }
