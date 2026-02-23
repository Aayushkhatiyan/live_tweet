"""
models/sarcasm_model.py
────────────────────────
Stage 4: Binary sarcasm / irony detection.
torch/transformers lazy-imported inside _load().
"""

from __future__ import annotations

import threading
from typing import Optional

from loguru import logger


class SarcasmModel:

    def __init__(self, model_id: str, device: str = "cpu") -> None:
        self.model_id = model_id
        self.device = device
        self._pipe: Optional[object] = None
        self._lock = threading.Lock()
        self._failed = False

    def _load(self) -> None:
        if self._pipe is not None or self._failed:
            return
        logger.info("Loading sarcasm model: {}", self.model_id)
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
            logger.info("Sarcasm model ready ✓")
        except Exception as exc:
            logger.warning("Sarcasm model failed to load ({}). Sarcasm detection disabled.", exc)
            self._failed = True

    def predict(self, text: str) -> dict:
        with self._lock:
            self._load()
            result = self._pipe(text, top_k=1)[0]  # type: ignore[call-arg,index]
        label = result["label"].upper()
        score = round(result["score"], 4)
        is_sarcastic = label in ("SARCASM", "LABEL_1", "1")
        sarcasm_score = score if is_sarcastic else round(1 - score, 4)
        return {"is_sarcastic": is_sarcastic, "sarcasm_score": sarcasm_score}
