from types import SimpleNamespace

import numpy as np
import pytest

from biometric.classification_config import ClassificationConfig, Matching
from biometric.experiment_runner import ExperimentRunner


def make_prepared(username, index):
    sample = SimpleNamespace(username=username, recording_id=f"{username}-{index}")
    return SimpleNamespace(sample=sample)


def make_runner():
    return ExperimentRunner(None, None, None, None, "unused")


def test_split_five_samples_gives_three_references_and_two_tests():
    prepared = []
    for index in range(5):
        prepared.append(make_prepared("anna", index))
    references, tests, skipped = make_runner().split_samples(prepared, 0.6)
    assert len(references) == 3
    assert len(tests) == 2
    assert skipped == []


def test_split_keeps_order_first_samples_are_references():
    prepared = []
    for index in range(5):
        prepared.append(make_prepared("anna", index))
    references, tests, skipped = make_runner().split_samples(prepared, 0.6)
    assert references[0].sample.recording_id == "anna-0"
    assert tests[-1].sample.recording_id == "anna-4"


def test_split_skips_user_with_one_sample():
    prepared = [make_prepared("anna", 0), make_prepared("anna", 1), make_prepared("jan", 0)]
    references, tests, skipped = make_runner().split_samples(prepared, 0.5)
    assert skipped == ["jan"]


def test_classify_min_picks_closest_user():
    distances = np.array([0.9, 0.2, 0.5, 0.4])
    users = ["anna", "jan", "anna", "jan"]
    predicted, best, margin, scores = ExperimentRunner.classify(distances, users, ClassificationConfig())
    assert predicted == "jan"
    assert best == pytest.approx(0.2)
    assert margin == pytest.approx(0.3)


def test_classify_mean():
    distances = np.array([0.1, 0.9, 0.4, 0.4])
    users = ["anna", "anna", "jan", "jan"]
    config = ClassificationConfig(matching=Matching.MEAN)
    predicted, best, margin, scores = ExperimentRunner.classify(distances, users, config)
    assert predicted == "jan"          # mean: anna 0.5, jan 0.4


def test_classify_threshold_rejects_far_sample():
    distances = np.array([2.0, 3.0])
    users = ["anna", "jan"]
    config = ClassificationConfig(acceptance_threshold=1.0)
    predicted, best, margin, scores = ExperimentRunner.classify(distances, users, config)
    assert predicted is None


def test_classify_ignores_infinite_distance():
    distances = np.array([np.inf, 0.7])
    users = ["anna", "jan"]
    predicted, best, margin, scores = ExperimentRunner.classify(distances, users, ClassificationConfig())
    assert predicted == "jan"


def test_length_difference_is_symmetric():
    assert ExperimentRunner.get_length_difference(2.0, 4.0) == pytest.approx(2.0)
    assert ExperimentRunner.get_length_difference(4.0, 2.0) == pytest.approx(2.0)