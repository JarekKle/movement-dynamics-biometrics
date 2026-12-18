from types import SimpleNamespace

import numpy as np
import pytest

from biometric.classification_config import ClassificationConfig, Matching
from biometric.experiment_runner import ExperimentRunner


def make_prepared_sample(username, index):
    sample = SimpleNamespace(username=username, recording_id=f"{username}-{index}")
    return SimpleNamespace(sample=sample)


def make_experiment_runner():
    return ExperimentRunner(None, None, None, None, "")


def test_split_ratio_appropriate_sample_distribution():
    prepared = []
    for index in range(5):
        prepared.append(make_prepared_sample("John", index))
    references_1, tests_1, skipped_1 = make_experiment_runner().split_samples(prepared, 0.6)
    references_2, tests_2, skipped_2 = make_experiment_runner().split_samples(prepared, 0.2)
    references_3, tests_3, skipped_3 = make_experiment_runner().split_samples(prepared, 0.5)

    assert len(references_1) == 3 and len(references_2) == 1 and len(references_3) == 2
    assert len(tests_1) == 2 and len(tests_2) == 4 and len(tests_3) == 3
    assert skipped_1 == skipped_2 == skipped_3 == []

def test_split_keeps_order_of_recordings():
    prepared = []
    for index in range(5):
        prepared.append(make_prepared_sample("John", index))
    references, tests, skipped = make_experiment_runner().split_samples(prepared, 0.6)
    assert references[0].sample.recording_id == "John-0"
    assert tests[-1].sample.recording_id == "John-4"


def test_split_skips_user_with_one_sample():
    prepared = []
    for index in range(2):
        prepared.append(make_prepared_sample("John", index))
    prepared.append(make_prepared_sample("Jane", 2))
    references, tests, skipped = make_experiment_runner().split_samples(prepared, 0.5)
    assert skipped == ["Jane"]


def test_classify_min_picks_closest_user():
    distances = np.array([0.9, 0.2, 0.5, 0.4])
    users = ["John", "Jane", "John", "Jane"]
    predicted, best, margin, scores = ExperimentRunner.classify(distances, users, ClassificationConfig())
    assert predicted == "Jane"
    assert best == pytest.approx(0.2)
    assert margin == pytest.approx(0.3)


def test_classify_mean():
    distances = np.array([0.1, 0.9, 0.4, 0.4])
    users = ["John", "John", "Jane", "Jane"]
    config = ClassificationConfig(matching=Matching.MEAN)
    predicted, best, margin, scores = ExperimentRunner.classify(distances, users, config)
    assert predicted == "Jane"
    assert best == pytest.approx(0.4)
    assert margin == pytest.approx(0.1)

def test_classify_threshold_rejects_far_sample():
    distances = np.array([2.0, 3.0])
    users = ["John", "Jane"]
    config = ClassificationConfig(acceptance_threshold=1.0)
    predicted, best, margin, scores = ExperimentRunner.classify(distances, users, config)
    assert predicted is None


def test_classify_ignores_infinite_distance():
    distances = np.array([np.inf, 0.7])
    users = ["John", "Jane"]
    predicted, best, margin, scores = ExperimentRunner.classify(distances, users, ClassificationConfig())
    assert predicted == "Jane"


def test_length_difference_is_symmetric():
    assert ExperimentRunner.get_length_difference(2.0, 4.0) == pytest.approx(2.0)
    assert ExperimentRunner.get_length_difference(4.0, 2.0) == pytest.approx(2.0)


def test_classification_config_validation():
    config = ClassificationConfig(
        desired_sample_rate=-1,
        trim_start_seconds=-1,
        smoothing_window=-1,
        inferred_weight=-1,
        bandwidth=-1,
        max_length_difference=-1,
        split_ratio=-1,
        k=-1
    )
    assert len(config.validate_config()) == 8
