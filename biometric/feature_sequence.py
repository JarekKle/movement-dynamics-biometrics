from dataclasses import dataclass

import numpy as np


@dataclass
class FeatureSequence:  # JointSequence converted to a class that will be input into the dtw algorithm.
    # Doesn't require values to be x, y, z coordinates.
    feature_names: list[str]
    timestamps: np.ndarray
    values: np.ndarray
    weights: np.ndarray
