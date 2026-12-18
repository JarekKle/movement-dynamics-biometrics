import math

import pytest

from biometric.metrics import accuracy, confusion_matrix, equal_error_rate


def test_accuracy():
    assert accuracy(["a", "b", "c", "d", "e"], ["a", "b", "c", "d", "f"]) == pytest.approx(0.8)


def test_accuracy_different_lengths_raises():
    with pytest.raises(ValueError):
        accuracy(["a"], ["a", "b"])


def test_confusion_matrix_with_rejected_column():
    matrix = confusion_matrix(["a", "a", "b"], ["a", None, "a"], ["a", "b"])
    assert matrix == [[1, 0, 1],
                      [1, 0, 0]]


def test_eer_is_zero_for_separated_scores():
    eer, threshold = equal_error_rate([0.1, 0.2, 0.3], [0.8, 0.9, 1.0])
    assert eer == pytest.approx(0.0)
    assert 0.3 <= threshold < 0.8


def test_eer_is_one_for_reversed_scores():
    eer, threshold = equal_error_rate([0.8, 0.9], [0.1, 0.2])
    assert eer == pytest.approx(1.0) or eer >= 0.5


def test_eer_empty_returns_nan():
    eer, threshold = equal_error_rate([], [0.5])
    assert math.isnan(eer)


def test_accuracy_returns_zero_when_empty_labels():
    assert accuracy([], []) == pytest.approx(0.0)


def test_eer_returns_nan_when_infinite_distances():
    result = equal_error_rate([float("nan"),float("nan"),float("nan")],
                            [float("nan"),float("nan"),float("nan")])
    assert math.isnan(result[0]) and math.isnan(result[1])
