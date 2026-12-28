from abc import ABC, abstractmethod
from collections.abc import KeysView

from domain.movement.skeleton_joints import SkeletonJoints


class ISkeletonModel(ABC):
    @abstractmethod
    def __init__(self):
        pass

    @abstractmethod
    def get_joints(self) -> list[SkeletonJoints]:
        pass

    @abstractmethod
    def get_joint(self, name: str) -> SkeletonJoints | None:
        pass

    @abstractmethod
    def get_bones(self) -> list[tuple[SkeletonJoints, SkeletonJoints]]:
        pass

    @abstractmethod
    def get_angles(self) -> dict[str, tuple[SkeletonJoints, SkeletonJoints, SkeletonJoints]]:
        pass

    @abstractmethod
    def generate_joint_selection_map(self) -> dict[SkeletonJoints, bool]:
        pass

    @abstractmethod
    def get_joint_names(self) -> KeysView[str]:
        pass

    @abstractmethod
    def get_joint_translation_map(self) -> dict[str, SkeletonJoints]:
        pass

    @abstractmethod
    def get_bones_translation_map(self) -> dict[str, list[tuple[SkeletonJoints, SkeletonJoints]]]:
        pass

    @abstractmethod
    def get_segment_joints_map(self) -> dict[str, list[SkeletonJoints]]:
        pass
