from dataclasses import dataclass
import numpy as np


@dataclass
class JointSequence:  # joint sequence with positions as x, y, z coordinates
    # as well as tracking states. Used for preprocessing
    joint_names: list[str]
    timestamps: np.ndarray
    positions: np.ndarray
    states: np.ndarray
