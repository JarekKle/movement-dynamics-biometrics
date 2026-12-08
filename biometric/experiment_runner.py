from dataclasses import dataclass

import numpy as np

from biometric.classification_config import ClassificationConfig
from domain.recording.movement_sample import MovementSample


@dataclass
class Experiment:
    name: str
    movement_name: str
    config: ClassificationConfig
    users: list[str] | None = None

@dataclass
class MovementSequence:
    movement_sample: MovementSample
    features: np.ndarray
    weights: np.ndarray

@dataclass
class ExperimentResult:
    experiment: Experiment
    accuracy: float
    eer: float
    eer_threshold: float
    predictions: list[dict]
    distance_matrix: np.ndarray
    duration_in_seconds: float

class ExperimentRunner:
    def __init__(self):
        pass
    def run(self, experiment):
        pass
    def select_samples(self, experiment):
        pass
    def split_samples(self, samples, split_ratio):
        pass
    def load_sequence(self, sample, config):
        pass
    def compute_distance_matrix(self, tests, references, config):
        pass
    def classify(self, distances, users, config):
        pass
    def evaluate(self, distance_matrix, tests, references, config):
        pass
    def save_results(self, result, tests, references):
        pass