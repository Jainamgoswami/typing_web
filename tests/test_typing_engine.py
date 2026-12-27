import pytest
from app.services.typing_engine import calculate_metrics, calculate_consistency, performance_label, is_valid_test


def test_wpm_and_accuracy_basic():
    target = "the quick brown fox jumps over the lazy dog"
    # 43 chars typed perfectly in 1 minute -> 43/5 = 8.6 WPM
    m = calculate_metrics(target, target, elapsed_seconds=60)
    assert m["correct_chars"] == len(target)
    assert m["incorrect_chars"] == 0
    assert m["accuracy"] == 100.0
    assert m["wpm"] == round((len(target) / 5) / 1.0, 2)
    assert m["gross_wpm"] == m["wpm"]
    assert m["cpm"] == float(len(target))


def test_wpm_with_errors_and_backspace_correction():
    target = "hello world"
    # typed 'hxllo world' then backspace corrected: final equals target
    typed = "hello world"
    m = calculate_metrics(target, typed, elapsed_seconds=30)
    assert m["wpm"] == round((len(target) / 5) / 0.5, 2)
    assert m["accuracy"] == 100.0


def test_accuracy_with_incorrect_chars():
    target = "hello world"
    typed = "hxllo wxrld"
    m = calculate_metrics(target, typed, elapsed_seconds=60)
    assert m["correct_chars"] == 9
    assert m["incorrect_chars"] == 2
    assert m["total_chars"] == 11
    assert m["accuracy"] == round(9 / 11 * 100, 2)


def test_zero_time_safe():
    m = calculate_metrics("hello", "hello", elapsed_seconds=0)
    assert m["wpm"] == 0
    assert m["gross_wpm"] == 0
    assert m["cpm"] == 0
    assert m["accuracy"] == 100.0


def test_extra_typed_characters_count_as_errors():
    target = "hi"
    typed = "hiii"
    m = calculate_metrics(target, typed, elapsed_seconds=60)
    assert m["correct_chars"] == 2
    assert m["incorrect_chars"] == 2
    assert m["accuracy"] == 50.0


def test_consistency():
    assert calculate_consistency([]) == 0.0
    assert calculate_consistency([50]) == 100.0
    assert calculate_consistency([50, 50, 50]) == 100.0
    assert calculate_consistency([20, 100]) < 80.0


@pytest.mark.parametrize("wpm,acc,expected", [
    (10, 70, "Beginner"),
    (25, 90, "Improving"),
    (45, 95, "Intermediate"),
    (60, 95, "Advanced"),
    (75, 97, "Professional"),
    (95, 98, "Expert"),
])
def test_performance_labels(wpm, acc, expected):
    assert performance_label(wpm, acc) == expected


def test_validity_checks():
    ok, _ = is_valid_test(60, 300, 60)
    assert ok is True
    ok, _ = is_valid_test(2, 10, 60)
    assert ok is False
    ok, _ = is_valid_test(60, 10000, 60)
    assert ok is False
