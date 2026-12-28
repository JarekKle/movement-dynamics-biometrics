import numpy as np


def accuracy(true_labels: list[str], predicted_labels: list[str | None]) -> float:
    if len(true_labels) != len(predicted_labels):
        raise ValueError(f"Label lengths do not match {len(true_labels)}!={len(predicted_labels)}.")
    if len(true_labels) == 0:
        return 0.0
    correct = 0
    for i in range(len(true_labels)):
        if true_labels[i] == predicted_labels[i]:
            correct += 1
    return correct / len(true_labels)


def confusion_matrix(true_labels: list[str], predicted_labels: list[str | None],
                     labels: list[str]) -> list[list[int]]:
    index = {label: i for i, label in enumerate(labels)}
    matrix = [[0] * (len(labels) + 1) for _ in labels]
    for i in range(len(true_labels)):
        if predicted_labels[i] is None:
            column = len(labels)
        else:
            column = index[predicted_labels[i]]
        matrix[index[true_labels[i]]][column] += 1
    return matrix


def equal_error_rate(genuine_distance: list[float], impostor_distance: list[float]):
    genuine = np.asarray(genuine_distance, dtype=float)
    impostor = np.asarray(impostor_distance, dtype=float)
    if len(genuine) == 0 or len(impostor) == 0:
        return float("nan"), float("nan")
    finite = np.concatenate([genuine, impostor])
    finite = finite[np.isfinite(finite)]
    if len(finite) == 0:
        return float("nan"), float("nan")

    thresholds = np.concatenate([[finite.min() - 1.0], np.unique(finite)])
    best_eer = 1.0
    best_threshold = float(thresholds[0])
    best_gap = float("inf")
    for threshold in thresholds:
        far = np.mean(impostor <= threshold)
        frr = np.mean(genuine > threshold)
        gap = abs(far - frr)
        if gap < best_gap:
            best_eer = (far + frr) / 2
            best_threshold = float(threshold)
            best_gap = gap
    return float(best_eer), best_threshold
