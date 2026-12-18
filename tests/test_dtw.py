import numpy as np
import pytest

from biometric.dynamic_time_warping import dtw_distance


def dtw_algorithm(a, b):
    n = len(a)
    m = len(b)
    DTW = np.full((n + 1, m + 1), np.inf)
    DTW[0, 0] = 0.0
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = np.linalg.norm(a[i - 1] - b[j - 1])
            DTW[i, j] = cost + min(DTW[i - 1, j], DTW[i, j - 1], DTW[i - 1, j - 1])
    return DTW[n, m] / (n + m)


def test_identical_sequences_have_zero_distance():
    values = np.random.default_rng(0).normal(size=(10, 3))
    assert dtw_distance(values, values) == pytest.approx(0.0)


def test_distance_is_symmetric():
    rng = np.random.default_rng(1)
    a = rng.normal(size=(10, 3))
    b = rng.normal(size=(15, 3))
    assert dtw_distance(a, b) == pytest.approx(dtw_distance(b, a))


@pytest.mark.parametrize("seed", range(10))
def test_matches_textbook_dtw_without_band(seed):
    rng = np.random.default_rng(seed)
    a = rng.normal(size=(rng.integers(5, 30), 3))
    b = rng.normal(size=(rng.integers(5, 30), 3))
    assert dtw_distance(a, b, bandwidth=1.0) == pytest.approx(dtw_algorithm(a, b))


def test_narrower_band_never_gives_smaller_distance():
    rng = np.random.default_rng(2)
    a = rng.normal(size=(15, 3))
    b = rng.normal(size=(10, 3))
    wide = dtw_distance(a, b, bandwidth=1.0)
    narrow = dtw_distance(a, b, bandwidth=0.1)
    assert narrow >= wide - 1e-8


def test_unit_weights_equal_no_weights():
    rng = np.random.default_rng(3)
    a = rng.normal(size=(15, 3))
    b = rng.normal(size=(18, 3))
    with_weights = dtw_distance(a, b, 1.0, np.ones(a.shape), np.ones(b.shape))
    assert with_weights == pytest.approx(dtw_distance(a, b))


def test_derivative_dtw_ignores_constant_offset():
    rng = np.random.default_rng(4)
    a = rng.normal(size=(15, 3))
    b = a + 5.0
    assert dtw_distance(a, b, derivative_dtw=True) == pytest.approx(0.0)
    assert dtw_distance(a, b) > 1.0


def test_empty_sequence_raises():
    with pytest.raises(ValueError):
        dtw_distance(np.empty((0, 3)), np.ones((5, 3)))


def test_different_feature_count_raises():
    with pytest.raises(ValueError):
        dtw_distance(np.ones((5, 3)), np.ones((5, 4)))