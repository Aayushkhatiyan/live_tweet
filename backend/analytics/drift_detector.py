"""
analytics/drift_detector.py
────────────────────────────
Temporal sentiment drift detector.

Uses an Exponentially Weighted Z-score (EWMA) on the rolling
sentiment_numeric stream to detect sudden shifts in crowd mood.

When |z| > DRIFT_THRESHOLD (default 2.5 σ), an alert is emitted.
This is one of the unique differentiators of this system vs. typical
GitHub sentiment projects.

Reference: ADWIN-inspired adaptive windowing simplified to EWMA for
real-time single-process use.
"""

from __future__ import annotations

import statistics
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Deque, Optional

from loguru import logger


@dataclass
class DriftAlert:
    timestamp: str
    z_score: float
    direction: str          # "positive_shift" | "negative_shift"
    mean_before: float
    mean_after: float
    message: str


class DriftDetector:
    """
    EWMA-based sentiment drift detector.

    Args:
        window_size:  Number of recent observations for baseline statistics
        alpha:        EWMA smoothing factor (lower = more history weight)
        threshold:    Z-score threshold to trigger an alert
    """

    def __init__(
        self,
        window_size: int = 30,
        alpha: float = 0.3,
        threshold: float = 2.5,
    ) -> None:
        self._window: Deque[float] = deque(maxlen=window_size)
        self._ewma: Optional[float] = None
        self._alpha = alpha
        self._threshold = threshold
        self._last_alert_ts: Optional[str] = None
        self._cooldown_readings = 10   # min readings between alerts
        self._readings_since_alert = 0

    def update(self, sentiment_numeric: float) -> Optional[DriftAlert]:
        """
        Feed one sentiment_numeric value in [-1, +1].
        Returns a DriftAlert if drift is detected, else None.
        """
        self._window.append(sentiment_numeric)
        self._readings_since_alert += 1

        # Initialise EWMA on first reading
        if self._ewma is None:
            self._ewma = sentiment_numeric
            return None

        # Update EWMA
        prev_ewma = self._ewma
        self._ewma = self._alpha * sentiment_numeric + (1 - self._alpha) * prev_ewma

        # Need at least window_size / 2 readings for reliable std
        if len(self._window) < max(5, len(self._window) // 2):
            return None

        window_list = list(self._window)
        try:
            std = statistics.stdev(window_list)
        except statistics.StatisticsError:
            return None

        if std < 1e-6:
            return None

        z_score = (sentiment_numeric - prev_ewma) / std

        # Fire alert only if threshold exceeded and cooldown elapsed
        if (
            abs(z_score) >= self._threshold
            and self._readings_since_alert >= self._cooldown_readings
        ):
            direction = "positive_shift" if z_score > 0 else "negative_shift"
            alert = DriftAlert(
                timestamp=datetime.now(timezone.utc).isoformat(),
                z_score=round(z_score, 3),
                direction=direction,
                mean_before=round(prev_ewma, 4),
                mean_after=round(self._ewma, 4),
                message=(
                    f"⚠️ Sentiment drift detected ({direction.replace('_', ' ')}). "
                    f"Z-score={z_score:.2f} — crowd mood shifted significantly."
                ),
            )
            self._readings_since_alert = 0
            logger.warning("DRIFT ALERT: z={:.2f} direction={}", z_score, direction)
            return alert

        return None

    @property
    def current_ewma(self) -> float:
        return round(self._ewma or 0.0, 4)

    @property
    def window_stats(self) -> dict:
        w = list(self._window)
        if not w:
            return {"mean": 0.0, "std": 0.0, "count": 0}
        try:
            std = statistics.stdev(w)
        except statistics.StatisticsError:
            std = 0.0
        return {
            "mean": round(statistics.mean(w), 4),
            "std": round(std, 4),
            "count": len(w),
        }
