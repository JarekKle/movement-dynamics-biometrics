from abc import ABC, abstractmethod


class ISkeletonRenderer(ABC):

    @abstractmethod
    def configure(self, allow_inferred):
        pass

    @abstractmethod
    def is_joint_tracked(self, joint):
        pass

    @abstractmethod
    def is_joint_inferred(self, joint):
        pass

    @abstractmethod
    def is_joint_not_tracked(self, joint):
        pass

    @abstractmethod
    def is_joint_allowed(self, joint):
        pass

    @abstractmethod
    def create_empty_frame(self, width=1920, height=1080):
        pass

    @abstractmethod
    def render_body_frame(self, frame, target_size=None):
        pass

    @abstractmethod
    def render_skeleton(self, frame, joints2d, joint_selection_map=None):
        pass

    @abstractmethod
    def render(self, frame, joints2d, joint_selection_map=None, target_size=None):
        pass

    @abstractmethod
    def render_on_black_frame(self, joints2d, joint_selection_map=None, width=1920, height=1080):
        pass

    @abstractmethod
    def set_allow_inferred(self, allow_inferred):
        pass
