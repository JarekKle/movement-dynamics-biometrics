from dataclasses import dataclass
from typing import Mapping

import numpy as np

from domain.movement.joint_position import JointPosition
from domain.movement.kinect.kinect_joints import KinectJoints


@dataclass
class JointSequence:
    joint_names: list[str]
    timestamps: np.ndarray
    positions: np.ndarray
    states: np.ndarray