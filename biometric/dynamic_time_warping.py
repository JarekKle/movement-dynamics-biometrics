import math

import numpy as np

from biometric.feature_sequence import FeatureSequence


def dtw_distance(values_a: np.ndarray, values_b: np.ndarray, bandwidth: float = 1.0,
                 weights_a: np.ndarray | None = None, weights_b: np.ndarray | None = None,
                 derivative_dtw: bool = False) -> float:
    values_a = np.asarray(values_a, dtype=float)
    values_b = np.asarray(values_b, dtype=float)
    if values_a.ndim == 1:
        values_a = values_a[:, np.newaxis]
    if values_b.ndim == 1:
        values_b = values_b[:, np.newaxis]
    n = len(values_a)
    m = len(values_b)
    if n == 0 or m == 0:
        raise ValueError("DTW cannot compare empty sequences.")
    if values_a.shape[1] != values_b.shape[1]:
        raise ValueError(f"Sequences have different numbers of features: {values_a.shape[1]}:{values_b.shape[1]}.")
    if weights_a is not None and weights_b is not None:
        weights_a = np.asarray(weights_a, dtype=float)
        weights_b = np.asarray(weights_b, dtype=float)
        if weights_a.ndim == 1:
            weights_a = weights_a[:, np.newaxis]
        if weights_b.ndim == 1:
            weights_b = weights_b[:, np.newaxis]
        if weights_a.shape != values_a.shape or weights_b.shape != values_b.shape:
            raise ValueError("Weights must have the same shape as values.")

    if derivative_dtw:
        if n < 2 or m < 2:
            raise ValueError("Derivative DTW requires at least 2 frames in both sequences.")
        values_a = np.gradient(values_a, axis=0)
        values_b = np.gradient(values_b, axis=0)

    differences = values_a[:, np.newaxis, :] - values_b[np.newaxis, :, :]
    squared = differences ** 2
    unweighted = np.sqrt(squared.sum(axis=2))
    if weights_a is None or weights_b is None:
        cost = unweighted.tolist()
    else:
        weights_a = np.asarray(weights_a, dtype=float)
        weights_b = np.asarray(weights_b, dtype=float)
        weights = weights_a[:, np.newaxis, :] * weights_b[np.newaxis, :, :]
        weight_sums = weights.sum(axis=2)
        feature_count = values_a.shape[1]
        weighted = np.sqrt(feature_count * (squared * weights).sum(axis=2) / np.maximum(weight_sums, 1e-12))
        cost = np.where(weight_sums > 0, weighted, unweighted).tolist()
    window = max(math.ceil(bandwidth * max(n, m)), abs(n - m))
    previous_row = [0.0] + [float("inf")] * m
    for i in range(1, n + 1):
        current_row = [float("inf")] * (m + 1)
        cost_row = cost[i - 1]
        first_j = max(1, i - window)
        last_j = min(m, i + window)
        for j in range(first_j, last_j + 1):
            best = previous_row[j]
            if current_row[j - 1] < best:
                best = current_row[j - 1]
            if previous_row[j - 1] < best:
                best = previous_row[j - 1]
            current_row[j] = cost_row[j - 1] + best
        previous_row = current_row
    return previous_row[m] / (n + m)


class DynamicTimeWarping:
    def __init__(self, bandwidth: float = 1.0, derivative_dtw: bool = False) -> None:
        self.bandwidth = bandwidth
        self.derivative_dtw = derivative_dtw

    def compare(self, features_a: FeatureSequence, features_b: FeatureSequence) -> float:
        if features_a.feature_names != features_b.feature_names:
            raise ValueError("Compared sequences have different features.")
        return dtw_distance(features_a.values, features_b.values, self.bandwidth,
                            features_a.weights, features_b.weights, self.derivative_dtw)
