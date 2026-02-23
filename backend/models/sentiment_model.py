"""
models/sentiment_model.py
──────────────────────────
Stage 2: DistilBERT fine-tuned on SST-2 (tweet-adapted).
3-class output: positive / negative / neutral.

torch/transformers are lazy-imported inside _load() so the server
starts immediately even if they are still being installed.
"""

from __future__ import annotations

import threading
from typing import Optional

from loguru import logger


class SentimentModel:

    def __init__(self, model_id: str, device: str = "cpu") -> None:
        self.model_id = model_id
        self.device = device
        self._pipe: Optional[object] = None
        self._lock = threading.Lock()
        self._failed = False  # set True after first failed load attempt

    def _load(self) -> None:
        if self._pipe is not None or self._failed:
            return
        logger.info("Loading sentiment model: {}", self.model_id)
        try:
            import torch
            from transformers import pipeline as hf_pipeline
            device_id = 0 if self.device == "cuda" and torch.cuda.is_available() else -1
            self._pipe = hf_pipeline(
                "text-classification",
                model=self.model_id,
                tokenizer=self.model_id,
                device=device_id,
                truncation=True,
                max_length=128,
            )
            logger.info("Sentiment model ready ✓")
        except Exception as exc:
            logger.warning("Sentiment model failed to load ({}). Will use VADER fallback.", exc)
            self._failed = True

    def predict(self, text: str) -> dict:
        with self._lock:
            self._load()
            result = self._pipe(text, top_k=1)[0]  # type: ignore[call-arg,index]
        label = result["label"].lower()
        if label == "label_1":
            label = "positive"
        elif label == "label_0":
            label = "negative"
        return {"label": label, "score": round(result["score"], 4)}

    def predict_batch(self, texts: list[str]) -> list[dict]:
        with self._lock:
            self._load()
            results = self._pipe(texts, top_k=1, batch_size=8)  # type: ignore[call-arg]
        output = []
        for r in results:
            item = r[0] if isinstance(r, list) else r
            label = item["label"].lower()
            if label == "label_1":
                label = "positive"
            elif label == "label_0":
                label = "negative"
            output.append({"label": label, "score": round(item["score"], 4)})
        return output
