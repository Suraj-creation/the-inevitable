"""
Tests for the Progress Service (SM-2 algorithm, mastery levels).
"""

from __future__ import annotations

import pytest
from app.services.progress_service import (
    ProgressService,
    _mastery_from_confidence,
    _quality_from_correctness,
    _sm2_update,
)
from app.models.models import MasteryLevel


# ═══════════════════════════════════════════════════════════════
# UNIT TESTS — Pure Functions
# ═══════════════════════════════════════════════════════════════


class TestSM2Algorithm:
    """Test the SM-2 spaced repetition algorithm."""

    def test_correct_answer_increases_interval(self):
        ease, interval = _sm2_update(
            quality=4, current_ease=2.5, current_interval=6, repetition_count=2
        )
        assert interval > 6
        assert ease >= 2.5

    def test_incorrect_answer_resets_interval(self):
        ease, interval = _sm2_update(
            quality=1, current_ease=2.5, current_interval=30, repetition_count=5
        )
        assert interval == 1  # Reset to 1 day

    def test_perfect_answer_highest_quality(self):
        ease, interval = _sm2_update(
            quality=5, current_ease=2.5, current_interval=6, repetition_count=2
        )
        assert ease > 2.5

    def test_ease_factor_never_below_minimum(self):
        ease, _ = _sm2_update(
            quality=0, current_ease=1.3, current_interval=1, repetition_count=0
        )
        assert ease >= 1.3

    def test_first_repetition(self):
        _, interval = _sm2_update(
            quality=4, current_ease=2.5, current_interval=1, repetition_count=0
        )
        assert interval == 1  # First successful rep = 1 day

    def test_second_repetition(self):
        _, interval = _sm2_update(
            quality=4, current_ease=2.5, current_interval=1, repetition_count=1
        )
        assert interval == 6  # Second successful rep = 6 days


class TestQualityFromCorrectness:
    """Test quality score derivation."""

    def test_incorrect_gives_low_quality(self):
        assert _quality_from_correctness(False) == 1

    def test_correct_slow_gives_3(self):
        assert _quality_from_correctness(True) == 3

    def test_correct_fast_gives_5(self):
        assert _quality_from_correctness(True, response_time_ms=3000) == 5

    def test_correct_moderate_gives_4(self):
        assert _quality_from_correctness(True, response_time_ms=10000) == 4


class TestMasteryFromConfidence:
    """Test mastery level determination."""

    def test_no_practice_is_not_started(self):
        level = _mastery_from_confidence(0.0, 0, 0)
        assert level == MasteryLevel.NOT_STARTED

    def test_low_confidence_is_beginner(self):
        level = _mastery_from_confidence(0.2, 3, 2)
        assert level == MasteryLevel.BEGINNER

    def test_medium_confidence_is_developing(self):
        level = _mastery_from_confidence(0.5, 5, 2)
        assert level == MasteryLevel.DEVELOPING

    def test_high_confidence_is_proficient(self):
        level = _mastery_from_confidence(0.75, 8, 1)
        assert level == MasteryLevel.PROFICIENT

    def test_very_high_confidence_is_mastered(self):
        level = _mastery_from_confidence(0.95, 10, 0)
        assert level == MasteryLevel.MASTERED

    def test_high_confidence_but_many_errors_not_mastered(self):
        level = _mastery_from_confidence(0.9, 5, 2)
        assert level != MasteryLevel.MASTERED
