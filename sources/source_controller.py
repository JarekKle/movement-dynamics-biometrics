import numpy as np

from domain.movement.joint_position import JointPosition
from domain.movement.kinect.joint_2d import Joint2D
from domain.recording.skeleton_frame import SkeletonFrame
from sources.iskeleton_renderer import ISkeletonRenderer
from sources.isource import ISource
from sources.tracking_status import TrackingStatus


class SourceController:
    def __init__(self, source: ISource, skeleton_renderer: ISkeletonRenderer, dynamic_tracking: bool,
                 allow_inferred: bool, joint_selection_map: dict) -> None:
        self.joint_selection_map = None
        self._joints2d = None
        self._joints_raw = None
        self._body = None
        self._frame = None
        self.fps = None
        self.min_fps = 5
        self.max_fps = 30
        self.frame_number = 0
        self.tracking_status = TrackingStatus.SOURCE_DISCONNECTED
        self.source = source
        self.skeleton_renderer = skeleton_renderer
        self._dynamic_tracking = dynamic_tracking
        self._allow_inferred = allow_inferred
        self.set_joint_selection_map(joint_selection_map)

    def configure(self, allow_inferred: bool, dynamic_tracking: bool) -> None:
        self._allow_inferred = allow_inferred
        self._dynamic_tracking = dynamic_tracking

    def set_source(self, source: ISource) -> None:
        self.source = source

    def is_dynamic_tracking_on(self) -> bool:
        return self._dynamic_tracking

    def get_new_frame(self) -> None:
        self.source.update()
        self._frame = self.source.get_color_frame()
        self._body = self.source.get_body_frame()
        self.frame_number += 1

    def get_joints_data(self) -> None:
        self._joints_raw = self.source.get_joints_raw()
        self._joints2d = self.source.joints_2d()

    def get_joints_2d_selected(self) -> list[Joint2D] | None:
        if self._joints2d is None:
            return None
        joints_2d_selected = []
        for i in range(len(self._joints2d)):
            if self.joint_selection_map[i]:
                joints_2d_selected.append(Joint2D(
                    i,
                    self._joints2d[i].x,
                    self._joints2d[i].y
                ))
        return joints_2d_selected

    def get_joints_as_skeleton_frame(self) -> SkeletonFrame | None:
        self._joints_raw = self.source.get_joints_raw()
        if not self._joints_raw:
            return None
        joint_positions = {}
        for joint_name, joint_cords in self._joints_raw.items():
            if self.joint_selection_map[joint_name]:
                if not self.is_joint_allowed(joint_cords):
                    return None

                joint_positions[joint_name.name] = JointPosition(
                    joint_cords[0][0],
                    joint_cords[0][1],
                    joint_cords[0][2],
                    joint_cords[1]
                )
        return SkeletonFrame(
            self.frame_number,
            self.source.get_body_frame_timestamp(),
            joint_positions
        )

    def get_display_frame(self, target_size: tuple[int, int] | None = None) \
            -> np.ndarray | None:
        self.get_new_frame()
        frame = self.skeleton_renderer.render_body_frame(
            frame=self._frame,
            target_size=target_size
        )
        return frame

    def get_display_frame_with_skeleton(self, target_size: tuple[int, int] | None = None) \
            -> np.ndarray | None:
        self.get_new_frame()
        self.get_joints_data()
        frame = self.skeleton_renderer.render(
            frame=self._frame,
            joints2d=self._joints2d,
            joint_selection_map=self.joint_selection_map,
            target_size=target_size
        )
        return frame

    def update_frame(self, dynamic_tracking: bool, target_size: tuple[int, int] | None = None)\
            -> np.ndarray | None:
        if self.source.is_opened() and self.source.is_running():
            if dynamic_tracking:
                new_frame = self.get_display_frame_with_skeleton(target_size)
            else:
                new_frame = self.get_display_frame(target_size)
            return new_frame
        return None

    def get_joints_raw(self) -> dict | None:
        return self._joints_raw

    def determine_tracking_status(self) -> None:
        new_status = self.tracking_status
        if not self.source.is_opened() or not self.source.is_available():
            new_status = TrackingStatus.SOURCE_DISCONNECTED
        elif not self.source.is_running():
            new_status = TrackingStatus.SOURCE_PAUSED
        else:
            body_count = self.source.count_tracked_bodies()
            if body_count == 0:
                if self.tracking_status is not TrackingStatus.PERSON_LOST:
                    new_status = TrackingStatus.NO_PEOPLE_TRACKED
            if body_count > 1:
                new_status = TrackingStatus.TOO_MANY_PEOPLE_TRACKED
            if body_count == 1:
                if self.is_required_joints_tracked():
                    new_status = TrackingStatus.ALL_REQUIRED_JOINTS_TRACKED
                else:
                    new_status = TrackingStatus.REQUIRED_JOINTS_NOT_TRACKED
            if new_status == TrackingStatus.NO_PEOPLE_TRACKED and (
                    self.tracking_status == TrackingStatus.REQUIRED_JOINTS_NOT_TRACKED
                    or self.tracking_status == TrackingStatus.ALL_REQUIRED_JOINTS_TRACKED):
                new_status = TrackingStatus.PERSON_LOST
        self.tracking_status = new_status

    def is_ready_to_record(self) -> bool:
        return self.tracking_status == TrackingStatus.ALL_REQUIRED_JOINTS_TRACKED

    def get_tracking_status(self) -> TrackingStatus:
        return self.tracking_status

    @staticmethod
    def is_joint_tracked(joint: list) -> bool:
        return joint[1] == 2

    @staticmethod
    def is_joint_inferred(joint: list) -> bool:
        return joint[1] == 1

    @staticmethod
    def is_joint_not_tracked(joint: list) -> bool:
        return joint[1] == 0

    def is_joint_allowed(self, joint: list) -> bool:
        if self._allow_inferred:
            return self.is_joint_inferred(joint) or self.is_joint_tracked(joint)
        else:
            return self.is_joint_tracked(joint)

    def is_required_joints_tracked(self) -> bool:
        if not self._dynamic_tracking:
            return True
        for joint, position in self._joints_raw.items():
            if self.joint_selection_map[joint]:
                if not self.is_joint_allowed(position):
                    print(f"Missing joint: {joint.name}")
                    return False
        return True

    def set_joint_selection_map(self, joint_selection_map: dict) -> None:
        self.joint_selection_map = joint_selection_map
        self.source.joint_selection_map = self.joint_selection_map

    def has_new_body_frame(self) -> bool:
        return self.source.has_new_body_frame()
