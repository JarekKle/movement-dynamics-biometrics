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
    desired_sample_rate: float | None = 15.0
    trim_start_seconds: float = 0.0
    trim_end_seconds: float = 0.0
    smoothing_window: int = 1
    first_frame_comparison: bool = True
    standardize_features: bool = True
    inferred_weight: float = 0.2
    bandwidth: float = 0.1
    derivative_dtw: bool = False
    max_length_difference: float = 2.0
    split_ratio: float = 0.6
    matching: Matching = Matching.MIN
    k: int = 1
    acceptance_threshold: float | None = None

    def validate_config(self) -> list[str]:
        errors = []
        if self.desired_sample_rate is not None and self.desired_sample_rate <= 0:
            errors.append("Sample rate must be positive or not set.")
        if self.trim_start_seconds < 0 or self.trim_end_seconds < 0:
            errors.append("Trim seconds must be non-negative.")
        if self.smoothing_window < 1 or self.smoothing_window % 2 == 0:
            errors.append("Smoothing window must be of odd size (1 for no smoothing).")
        if self.inferred_weight < 0 or self.inferred_weight > 1:
            errors.append("Inferred weight must be in range [0, 1].")
        if self.bandwidth <= 0 or self.bandwidth > 1:
            errors.append("Bandwidth must be in range (0, 1].")
        if self.max_length_difference < 1:
            errors.append("Maximum length difference must be not less than 1.")
        if self.split_ratio <= 0 or self.split_ratio >= 1:
            errors.append("Split ratio must be in range (0, 1).")
        if self.k < 1:
            errors.append("k must be not less than 1.")
        return errors
