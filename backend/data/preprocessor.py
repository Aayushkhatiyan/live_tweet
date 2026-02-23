"""
data/preprocessor.py
─────────────────────
Cleans and normalises raw tweet text before ML inference.

Pipeline:
  1. Decode HTML entities
  2. Remove URLs
  3. Remove @mentions (configurable: keep or strip)
  4. Expand contractions
  5. Expand emoji to text description
  6. Normalise whitespace
  7. Language detection (drop non-English if strict=True)
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Optional

import emoji
from langdetect import detect, LangDetectException
from loguru import logger

# ── Contraction map (top 60 English contractions) ────────────────────────────
_CONTRACTIONS: dict[str, str] = {
    "ain't": "is not", "aren't": "are not", "can't": "cannot",
    "couldn't": "could not", "didn't": "did not", "doesn't": "does not",
    "don't": "do not", "hadn't": "had not", "hasn't": "has not",
    "haven't": "have not", "he'd": "he would", "he'll": "he will",
    "he's": "he is", "i'd": "i would", "i'll": "i will", "i'm": "i am",
    "i've": "i have", "isn't": "is not", "it's": "it is",
    "let's": "let us", "mightn't": "might not", "mustn't": "must not",
    "shan't": "shall not", "she'd": "she would", "she'll": "she will",
    "she's": "she is", "shouldn't": "should not", "that's": "that is",
    "there's": "there is", "they'd": "they would", "they'll": "they will",
    "they're": "they are", "they've": "they have", "wasn't": "was not",
    "we'd": "we would", "we're": "we are", "we've": "we have",
    "weren't": "were not", "what'll": "what will", "what're": "what are",
    "what's": "what is", "what've": "what have", "where's": "where is",
    "who'd": "who would", "who'll": "who will", "who're": "who are",
    "who's": "who is", "who've": "who have", "won't": "will not",
    "wouldn't": "would not", "you'd": "you would", "you'll": "you will",
    "you're": "you are", "you've": "you have",
}

_CONTRACTION_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in _CONTRACTIONS.keys()) + r")\b",
    re.IGNORECASE,
)


@dataclass
class PreprocessConfig:
    remove_urls: bool = True
    remove_mentions: bool = True
    remove_hashtag_symbol: bool = True   # keep word, remove #
    expand_contractions: bool = True
    expand_emojis: bool = True
    strict_english: bool = True           # drop tweets not detected as English
    min_length: int = 3                   # min token count after cleaning


class TweetPreprocessor:
    """Stateless tweet preprocessor. Thread-safe."""

    def __init__(self, config: Optional[PreprocessConfig] = None):
        self.cfg = config or PreprocessConfig()

    # ── Public API ────────────────────────────────────────────────────────────

    def clean(self, raw_text: str) -> Optional[str]:
        """
        Returns cleaned text or None if the tweet should be discarded.
        """
        text = html.unescape(raw_text)

        if self.cfg.remove_urls:
            text = self._remove_urls(text)

        if self.cfg.remove_mentions:
            text = re.sub(r"@\w+", "", text)

        if self.cfg.remove_hashtag_symbol:
            text = re.sub(r"#(\w+)", r"\1", text)

        if self.cfg.expand_emojis:
            # Replace emoji with a simple space (keeps sentiment meaning via text)
            text = emoji.replace_emoji(text, replace=' ')

        if self.cfg.expand_contractions:
            text = self._expand_contractions(text)

        # Normalise whitespace
        text = re.sub(r"\s+", " ", text).strip()

        # Minimum length gate
        if len(text.split()) < self.cfg.min_length:
            return None

        # Language detection
        if self.cfg.strict_english and not self._is_english(text):
            return None

        return text

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _remove_urls(text: str) -> str:
        # Match http/https URLs and bare t.co paths
        return re.sub(
            r"(https?://\S+|www\.\S+)",
            "",
            text,
        )

    @staticmethod
    def _expand_contractions(text: str) -> str:
        def _replace(match: re.Match) -> str:
            return _CONTRACTIONS.get(match.group().lower(), match.group())

        return _CONTRACTION_PATTERN.sub(_replace, text)

    @staticmethod
    def _is_english(text: str) -> bool:
        try:
            return detect(text) == "en"
        except LangDetectException:
            return False
