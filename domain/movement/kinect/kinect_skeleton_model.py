from collections.abc import KeysView

from domain.movement.kinect.kinect_angles import KinectAngles
from domain.movement.kinect.kinect_bones import KinectBones
from domain.movement.iskeleton_model import ISkeletonModel
from domain.movement.kinect.kinect_joints import KinectJoints


class KinectSkeletonModel(ISkeletonModel):
    def __init__(self) -> None:
        self._joint_map = {
            "spine_base": KinectJoints.SPINE_BASE,
            "shoulder_left": KinectJoints.SHOULDER_LEFT,
            "shoulder_right": KinectJoints.SHOULDER_RIGHT,
            "spine_mid": KinectJoints.SPINE_MID,
            "neck": KinectJoints.NECK,
            "head": KinectJoints.HEAD,
            "spine_shoulder": KinectJoints.SPINE_SHOULDER,
            "elbow_left": KinectJoints.ELBOW_LEFT,
            "wrist_left": KinectJoints.WRIST_LEFT,
            "hand_left": KinectJoints.HAND_LEFT,
            "hand_tip_left": KinectJoints.HAND_TIP_LEFT,
            "thumb_left": KinectJoints.THUMB_LEFT,
            "elbow_right": KinectJoints.ELBOW_RIGHT,
            "wrist_right": KinectJoints.WRIST_RIGHT,
            "hand_right": KinectJoints.HAND_RIGHT,
            "hand_tip_right": KinectJoints.HAND_TIP_RIGHT,
            "thumb_right": KinectJoints.THUMB_RIGHT,
            "hip_left": KinectJoints.HIP_LEFT,
            "knee_left": KinectJoints.KNEE_LEFT,
            "ankle_left": KinectJoints.ANKLE_LEFT,
            "foot_left": KinectJoints.FOOT_LEFT,
            "hip_right": KinectJoints.HIP_RIGHT,
            "knee_right": KinectJoints.KNEE_RIGHT,
            "ankle_right": KinectJoints.ANKLE_RIGHT,
            "foot_right": KinectJoints.FOOT_RIGHT
        }
        self._joint_translation_map = {
            "Spine base": KinectJoints.SPINE_BASE,
            "Left shoulder": KinectJoints.SHOULDER_LEFT,
            "Right shoulder": KinectJoints.SHOULDER_RIGHT,
            "Middle of the spine": KinectJoints.SPINE_MID,
            "Neck": KinectJoints.NECK,
            "Head": KinectJoints.HEAD,
            "Spine shoulder": KinectJoints.SPINE_SHOULDER,
            "Left elbow": KinectJoints.ELBOW_LEFT,
            "Left wrist": KinectJoints.WRIST_LEFT,
            "Left hand": KinectJoints.HAND_LEFT,
            "Left hand tip": KinectJoints.HAND_TIP_LEFT,
            "Left thumb": KinectJoints.THUMB_LEFT,
            "Right elbow": KinectJoints.ELBOW_RIGHT,
            "Right wrist": KinectJoints.WRIST_RIGHT,
            "Right hand": KinectJoints.HAND_RIGHT,
            "Right hand tip": KinectJoints.HAND_TIP_RIGHT,
            "Right thumb": KinectJoints.THUMB_RIGHT,
            "Left hip": KinectJoints.HIP_LEFT,
            "Left knee": KinectJoints.KNEE_LEFT,
            "Left ankle": KinectJoints.ANKLE_LEFT,
            "Left foot": KinectJoints.FOOT_LEFT,
            "Right hip": KinectJoints.HIP_RIGHT,
            "Right knee": KinectJoints.KNEE_RIGHT,
            "Right ankle": KinectJoints.ANKLE_RIGHT,
            "Right foot": KinectJoints.FOOT_RIGHT
        }
        self._bones_translation_map = {
            "Spine": KinectBones.SPINE,
            "Left arm": KinectBones.LEFT_ARM,
            "Left hand": KinectBones.LEFT_HAND,
            "Right arm": KinectBones.RIGHT_ARM,
            "Right hand": KinectBones.RIGHT_HAND,
            "Left leg": KinectBones.LEFT_LEG,
            "Left foot": KinectBones.LEFT_FOOT,
            "Right leg": KinectBones.RIGHT_LEG,
            "Right foot": KinectBones.RIGHT_FOOT
        }
        self._segment_joints_map = {
            "Spine": [KinectJoints.HEAD, KinectJoints.NECK, KinectJoints.SPINE_SHOULDER,
                      KinectJoints.SPINE_MID, KinectJoints.SPINE_BASE],
            "Left arm": [KinectJoints.SHOULDER_LEFT, KinectJoints.ELBOW_LEFT],
            "Left hand": [KinectJoints.WRIST_LEFT, KinectJoints.HAND_LEFT,
                          KinectJoints.HAND_TIP_LEFT, KinectJoints.THUMB_LEFT],
            "Right arm": [KinectJoints.SHOULDER_RIGHT, KinectJoints.ELBOW_RIGHT],
            "Right hand": [KinectJoints.WRIST_RIGHT, KinectJoints.HAND_RIGHT,
                           KinectJoints.HAND_TIP_RIGHT, KinectJoints.THUMB_RIGHT],
            "Left leg": [KinectJoints.HIP_LEFT, KinectJoints.KNEE_LEFT],
            "Left foot": [KinectJoints.ANKLE_LEFT, KinectJoints.FOOT_LEFT],
            "Right leg": [KinectJoints.HIP_RIGHT, KinectJoints.KNEE_RIGHT],
            "Right foot": [KinectJoints.ANKLE_RIGHT, KinectJoints.FOOT_RIGHT],
        }

        self._joint_names_map = {value: name for name, value in self._joint_map.items()}

    def generate_joint_selection_map(self) -> dict[KinectJoints, bool]:
        joints = self.get_joints()
        joint_selection_map = {}
        for joint in joints:
            joint_selection_map[joint] = True
        return joint_selection_map

    def get_joints(self) -> list[KinectJoints]:
        return KinectJoints.get_joints()

    def get_joint_names(self) -> KeysView[str]:
        return self._joint_map.keys()

    def get_joint_translation_map(self) -> dict[str, KinectJoints]:
        return self._joint_translation_map

    def get_joint(self, name: str) -> KinectJoints | None:
        return self._joint_map.get(name)

    def get_bones(self) -> list[tuple[KinectJoints, KinectJoints]]:
        return KinectBones.get_bones()

    def get_bones_translation_map(self) -> dict[str, list[tuple[KinectJoints, KinectJoints]]]:
        return self._bones_translation_map

    def get_angles(self) -> dict[str, tuple[KinectJoints, KinectJoints, KinectJoints]]:
        return KinectAngles.get_angles()

    def get_segment_joints_map(self) -> dict[str, list[KinectJoints]]:
        return self._segment_joints_map
