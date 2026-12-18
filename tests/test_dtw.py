from types import SimpleNamespace

import numpy as np
import pytest

from biometric.dynamic_time_warping import dtw_distance, DynamicTimeWarping
from biometric.feature_sequence import FeatureSequence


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

def make_features(values, weights=None, names=None):
    frame_count, feature_count = values.shape
    if weights is None:
        weights = np.ones(values.shape)
    if names is None:
        names = []
        for index in range(feature_count):
            names.append(f"feature_{index}")
    return FeatureSequence(
        feature_names=names,
        timestamps=np.arange(frame_count) / 15.0,
        values=values,
        weights=weights
    )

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


def test_one_dimensional_values_get_new_dimension():
    rng = np.random.default_rng(5)
    a = rng.normal(size=10)
    b = rng.normal(size=15)
    expected = dtw_distance(a[:, np.newaxis], b[:, np.newaxis])
    assert dtw_distance(a, b) == pytest.approx(expected)


def test_derivative_dtw_with_one_frame_raises():
    rng = np.random.default_rng(6)
    a = rng.normal(size=(1, 3))
    b = rng.normal(size=(3, 3))
    with pytest.raises(ValueError):
        dtw_distance(a, b, derivative_dtw=True)


def test_dtw_class_gets_parameters():
    dtw_1 = DynamicTimeWarping(0.5, True)
    dtw_2 = DynamicTimeWarping()
    assert dtw_1.bandwidth == 0.5 and dtw_1.derivative_dtw
    assert dtw_2.bandwidth == 1.0 and not dtw_2.derivative_dtw

def test_dtw_class_compare_method_raises():
    dtw = DynamicTimeWarping()
    features_a = SimpleNamespace(feature_names=["left_thumb","right_thumb"])
    features_b = SimpleNamespace(feature_names=["left_thumb"])
    with pytest.raises(ValueError):
        dtw.compare(features_a, features_b)


@pytest.mark.parametrize("bandwidth, derivative", [(1.0, False), (0.1, False), (0.3, True)])
def test_compare_passes_all_parameters_to_dtw_distance(bandwidth, derivative):
    rng = np.random.default_rng(7)
    a = rng.normal(size=(30, 3))
    b = rng.normal(size=(40, 3))
    weights_a = rng.uniform(0.2, 1.0, size=a.shape)
    weights_b = rng.uniform(0.2, 1.0, size=b.shape)
    dtw = DynamicTimeWarping(bandwidth, derivative)

    result = dtw.compare(make_features(a, weights_a), make_features(b, weights_b))

    expected = dtw_distance(a, b, bandwidth, weights_a, weights_b, derivative)
    assert result == pytest.approx(expected)

def test_one_dimensional_weights_are_accepted():
    a = [0.0, 0.5, 1.0]
    b = [0.0, 0.4, 1.0, 0.9]
    with_weights = dtw_distance(a, b, 1.0, [1.0, 1.0, 1.0], [1.0, 1.0, 1.0, 1.0])
    assert with_weights == pytest.approx(dtw_distance(a, b))


def test_weights_with_wrong_shape_raise():
    with pytest.raises(ValueError):
        dtw_distance(np.ones((3, 2)), np.ones((3, 2)), 1.0, np.ones((3, 1)), np.ones((3, 2)))