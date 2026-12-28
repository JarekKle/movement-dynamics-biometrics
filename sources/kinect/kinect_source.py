from __future__ import annotations

from types import TracebackType
from typing import Any
from comtypes import COMError
from pykinect2 import PyKinectRuntime, PyKinectV2

from domain.movement.kinect.kinect_joints import KinectJoints
from sources.isource import ISource
import numpy as np
import time


class KinectSource(ISource):
    def __init__(self) -> None:
        self._running = False
        self._kinect: PyKinectRuntime.PyKinectRuntime | None = None
        self.frame_types = (
                PyKinectV2.FrameSourceTypes_Color |
                PyKinectV2.FrameSourceTypes_Body
        )
        self._joint_cords = {}
        self._last_body_frame = None
        self._last_color_frame = None
        self.joint_selection_map = None
        self._last_body_frame_time = None
        self._new_body_frame = False
        self._body_frame_timestamp = None

    def __enter__(self) -> KinectSource:
        self.open()
        return self

    def __exit__(self, exc_type: type[BaseException] | None, exc_val: BaseException | None,
                 exc_tb: TracebackType | None) -> None:
        self.close()

    def configure(self, **kwargs: Any) -> None:
        if "frame_types" in kwargs:
            self.frame_types = kwargs["frame_types"]

    def open(self) -> None:
        if self.is_opened():
            self.start()
            return
        self._kinect = PyKinectRuntime.PyKinectRuntime(self.frame_types)
        self.start()

    def close(self) -> None:
        if self.is_opened():
            self._kinect.close()
            self._kinect = None
        self._running = False
        self._last_body_frame_time = None
        self._new_body_frame = False
        self._body_frame_timestamp = None

    def stop(self) -> None:
        if self.is_opened():
            self._running = False

    def start(self) -> None:
        if self.is_opened():
            self._running = True

    def is_opened(self) -> bool:
        return self._kinect is not None

    def is_available(self) -> bool:
        if self._kinect is None:
            return False
        try:
            return self._kinect._sensor.IsAvailable
        except (COMError, ValueError, OSError):
            return False

    def is_running(self) -> bool:
        return self._running

    def read_body(self) -> None:
        self._new_body_frame = False
        if not self.is_opened() or not self.is_running():
            return None
        frame_time = self._kinect._last_body_frame_time
        if frame_time == self._last_body_frame_time:
            return None
        body_frame = self._kinect.get_last_body_frame()
        if body_frame is None:
            return None
        self._last_body_frame = body_frame
        self._last_body_frame_time = frame_time
        self._body_frame_timestamp = time.time()
        self._new_body_frame = True
        return None

    def read_color(self) -> None:
        if not self.is_opened() or not self.is_running():
            return None
        if self._kinect.has_new_color_frame():
            self._last_color_frame = self._kinect.get_last_color_frame()
        return None

    def get_color_frame(self) -> np.ndarray | None:
        return self._last_color_frame

    def get_body_frame(self) -> Any:
        return self._last_body_frame

    def update(self) -> None:
        if not self.is_available():
            self._last_body_frame = None
            self._last_color_frame = None
            self._new_body_frame = False
            return
        self.read_color()
        self.read_body()

    def joint_xyz(self, joint: Any) -> np.ndarray:
        return np.array([
            joint.Position.x,
            joint.Position.y,
            joint.Position.z
        ])

    def count_tracked_bodies(self) -> int | None:
        if not self.is_opened() or not self.is_running():
            return None
        if self._last_body_frame is None:
            return 0
        body_count = 0
        for body in self._last_body_frame.bodies:
            if body.is_tracked:
                body_count += 1
        return body_count

    def get_joints_raw(self) -> dict | None:
        joint_cords_raw = {}
        if not self.is_opened() or not self.is_running():
            return None
        if self._last_body_frame is not None:
            if self.count_tracked_bodies() > 1:
                return None
            for i in range(self._kinect.max_body_count):

                body = self._last_body_frame.bodies[i]

                if not body.is_tracked:
                    continue
                joints = body.joints

                for joint in KinectJoints.get_joints():
                    tracked = joints[joint].TrackingState
                    joint_cords_raw[joint] = [self.joint_xyz(joints[joint]), tracked]
        return joint_cords_raw

    def joints_2d(self) -> Any:
        body_frame = self._last_body_frame
        if body_frame is not None:
            for i in range(self._kinect.max_body_count):

                body = body_frame.bodies[i]

                if not body.is_tracked:
                    continue
                joints = body.joints
                joint_points = self._kinect.body_joints_to_color_space(joints)
                return joint_points

    def get_joint_cords(self) -> dict:
        return self._joint_cords

    def update_joint_cords(self) -> None:
        if not self.is_opened() or not self.is_running():
            return
        if self._last_body_frame is not None:
            for i in range(self._kinect.max_body_count):

                body = self._last_body_frame.bodies[i]

                if not body.is_tracked:
                    continue
                joints = body.joints

                for joint in KinectJoints.get_joints():
                    self._joint_cords[joint] = self.joint_xyz(joints[joint])

    def has_new_body_frame(self) -> bool:
        return self._new_body_frame

    def get_body_frame_timestamp(self) -> float | None:
        return self._body_frame_timestamp
