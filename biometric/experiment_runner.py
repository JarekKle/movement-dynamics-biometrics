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
