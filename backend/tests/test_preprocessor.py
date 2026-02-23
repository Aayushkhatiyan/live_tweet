"""
tests/test_preprocessor.py
───────────────────────────
Unit tests for the tweet preprocessor pipeline.
"""

import pytest
from data.preprocessor import TweetPreprocessor, PreprocessConfig


@pytest.fixture
def preprocessor():
    return TweetPreprocessor(PreprocessConfig(strict_english=False))


def test_removes_urls(preprocessor):
    text = "Check this out https://t.co/abc123 amazing!"
    result = preprocessor.clean(text)
    assert "https" not in result
    assert "amazing" in result


def test_removes_mentions(preprocessor):
    result = preprocessor.clean("Hey @Samsung this is great!")
    assert "@Samsung" not in result
    assert "great" in result


def test_removes_hashtag_symbol_keeps_word(preprocessor):
    result = preprocessor.clean("Love #innovation and #tech today!")
    assert "#" not in result
    assert "innovation" in result


def test_expands_contractions(preprocessor):
    result = preprocessor.clean("I can't believe it. They didn't show up.")
    assert "cannot" in result
    assert "did not" in result


def test_expands_emoji(preprocessor):
    result = preprocessor.clean("I love this 😊 so much!")
    assert "😊" not in result   # raw emoji removed
    assert len(result) > 5


def test_short_tweet_discarded(preprocessor):
    result = preprocessor.clean("Hi!")
    assert result is None


def test_normal_tweet_passes(preprocessor):
    result = preprocessor.clean("Samsung Innovation Campus is a fantastic program for students.")
    assert result is not None
    assert len(result.split()) >= 3


def test_html_entity_decoded(preprocessor):
    result = preprocessor.clean("I &amp; my team love this &lt;project&gt;.")
    assert "&amp;" not in result
    assert "&" in result
