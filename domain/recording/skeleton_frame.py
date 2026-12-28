from dataclasses import dataclass
from typing import Mapping

from domain.movement.joint_position import JointPosition
from domain.movement.kinect.kinect_joints import KinectJoints
from domain.movement.skeleton_joints import SkeletonJoints


@dataclass
class SkeletonFrame:
    frame_number: int
    timestamp: float
    joints: Mapping[SkeletonJoints, JointPosition]
