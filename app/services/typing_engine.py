"""Typing calculation utilities.

All time values are in seconds unless noted.
WPM uses the standard 5-characters-per-word convention.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


def _safe_div(num: float, den: float) -> float:
    return float(num) / float(den) if den else 0.0


def normalize_typed_text(text: str) -> str:
    """Normalize line endings for consistent comparison."""
    if text is None:
        return ""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def calculate_metrics(
    target_text: str,
    typed_text: str,
    elapsed_seconds: float,
    duration_seconds: int | None = None,
    language: str = "english",
) -> dict:
    """Calculate typing metrics.

    - Correct/incorrect are based on character-by-character comparison against target.
    - total_chars is total typed attempts (len of typed_text).
    - WPM is based on correct characters (net) and total typed (gross/raw) using 5 chars/word.
    """
    target = normalize_typed_text(target_text)
    typed = normalize_typed_text(typed_text)

    elapsed_seconds = max(0.0, float(elapsed_seconds))
    elapsed_minutes = elapsed_seconds / 60.0 if elapsed_seconds > 0 else 0.0

    total_typed = len(typed)
    correct_chars = 0
    incorrect_chars = 0

    compare_len = min(len(target), len(typed))
    for i in range(compare_len):
        if typed[i] == target[i]:
            correct_chars += 1
        else:
            incorrect_chars += 1

    # Extra typed chars beyond target count as incorrect
    if total_typed > len(target):
        incorrect_chars += (total_typed - len(target))

    # Accuracy based on attempts
    accuracy = (_safe_div(correct_chars, total_typed) * 100.0) if total_typed > 0 else 0.0
    accuracy = max(0.0, min(100.0, accuracy))

    net_wpm = _safe_div(correct_chars / 5.0, elapsed_minutes)
    gross_wpm = _safe_div(total_typed / 5.0, elapsed_minutes)
    raw_wpm = gross_wpm
    cpm = _safe_div(correct_chars, elapsed_minutes)

    # Word counts (compare space-delimited tokens against target tokens)
    target_words = target.split()
    typed_words = typed.split()
    correct_words = 0
    incorrect_words = 0
    for i, tw in enumerate(typed_words):
        if i < len(target_words) and tw == target_words[i]:
            correct_words += 1
        else:
            incorrect_words += 1

    errors_per_min = _safe_div(incorrect_chars, elapsed_minutes)
    completion_rate = (_safe_div(total_typed, len(target)) * 100.0) if len(target) > 0 else 0.0
    completion_rate = max(0.0, min(100.0, completion_rate))

    # Consistency is computed from periodic WPM samples when provided by caller.
    # Here we return 0 placeholder; service/UI can pass series-based consistency.
    return {
        "wpm": round(net_wpm, 2),
        "gross_wpm": round(gross_wpm, 2),
        "raw_wpm": round(raw_wpm, 2),
        "cpm": round(cpm, 2),
        "accuracy": round(accuracy, 2),
        "correct_chars": correct_chars,
        "incorrect_chars": incorrect_chars,
        "total_chars": total_typed,
        "correct_words": correct_words,
        "incorrect_words": incorrect_words,
        "errors_per_min": round(errors_per_min, 2),
        "completion_rate": round(completion_rate, 2),
        "consistency": 0.0,
        "elapsed_seconds": round(elapsed_seconds, 2),
        "duration_seconds": duration_seconds or 0,
        "language": (language or "english").lower(),
    }


def calculate_consistency(wpm_samples: list[float]) -> float:
    """Consistency as 100 - CV%, clamped to [0,100]."""
    samples = [float(x) for x in (wpm_samples or []) if x is not None]
    if len(samples) < 2:
        return 100.0 if len(samples) == 1 else 0.0
    mean = sum(samples) / len(samples)
    if mean <= 0:
        return 0.0
    var = sum((x - mean) ** 2 for x in samples) / len(samples)
    std = math.sqrt(var)
    cv = (std / mean) * 100.0
    consistency = max(0.0, min(100.0, 100.0 - cv))
    return round(consistency, 2)


def performance_label(wpm: float, accuracy: float) -> str:
    """Return a human-friendly performance label."""
    wpm = float(wpm or 0)
    accuracy = float(accuracy or 0)
    if accuracy < 80:
        return "Beginner"
    if wpm >= 90 and accuracy >= 97:
        return "Expert"
    if wpm >= 70 and accuracy >= 95:
        return "Professional"
    if wpm >= 55 and accuracy >= 93:
        return "Advanced"
    if wpm >= 35 and accuracy >= 90:
        return "Intermediate"
    if wpm >= 20:
        return "Improving"
    return "Beginner"


def is_valid_test(elapsed_seconds: float, total_chars: int, duration_seconds: int) -> tuple[bool, str]:
    """Basic anti-cheat / validity checks."""
    if elapsed_seconds < 5:
        return False, "Test was too short to be counted."
    if total_chars < 5:
        return False, "Not enough typed characters to count the test."
    # prevent impossible speeds (e.g., > 350 WPM)
    minutes = elapsed_seconds / 60.0
    if minutes > 0:
        wpm = (total_chars / 5.0) / minutes
        if wpm > 350:
            return False, "Typing speed appears invalid."
    # elapsed should not exceed duration excessively for timed tests
    if duration_seconds and elapsed_seconds > duration_seconds + 5:
        return False, "Elapsed time exceeds the allowed duration."
    return True, ""
