from abc import ABC, abstractmethod


class ISkeletonModel(ABC):
    @abstractmethod
    def __init__(self):
        pass

    @abstractmethod
    def get_joints(self):
        pass

    @abstractmethod
    def get_joint(self, name: str):
        pass

    @abstractmethod
    def get_bones(self):
        pass

    @abstractmethod
    def get_angles(self):
        pass

    @abstractmethod
    def generate_joint_selection_map(self):
        pass

    @abstractmethod
    def get_joint_names(self):
        pass

    @abstractmethod
    def get_joint_translation_map(self):
        pass

    @abstractmethod
    def get_bones_translation_map(self):
        pass

    @abstractmethod
    def get_segment_joints_map(self):
        pass