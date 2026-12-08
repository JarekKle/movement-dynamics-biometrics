from dataclasses import dataclass
from enum import Enum


class Feature(Enum):
    NORMALIZED_POSITIONS = "normalized_positions"
    ANGLES = "angles"
    POSITION_VELOCITIES = "position_velocities"
    ANGLE_VELOCITIES = "angle_velocities"
    ANGLES_AND_VELOCITIES = "angles_and_velocities"


class Matching(Enum):
    MIN = "min"
    MEAN = "mean"
    KNN = "knn"
class BodySegment(Enum):
    UPPER_BODY = "upper_body"
    LOWER_BODY = "lower_body"
    WHOLE_BODY = "whole_body"
@dataclass
class ClassificationConfig:
    body_segment: BodySegment = BodySegment.WHOLE_BODY
    features: Feature = Feature.NORMALIZED_POSITIONS
    desired_sample_rate: float = 15.0
    trim_start_seconds: float = 0.0
    trim_end_seconds: float = 0.0
    smoothing_window: int = 1
    first_frame_comparison: bool = True
    standardize_features: bool = True
    inferred_weight: float = 0.2
    bandwidth: float = 0.1
    derivative_dtw: bool = False
    max_length_difference: float = 2.0
    reference_samples: int = 5
    matching: Matching = Matching.MIN
    k: int = 1
    acceptance_threshold: float | None = None
