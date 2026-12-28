import json
import os
from dataclasses import asdict

from domain.movement.joint_position import JointPosition
from domain.movement.kinect.kinect_joints import KinectJoints
from domain.recording.skeleton_frame import SkeletonFrame
from domain.recording.skeleton_image_recording import SkeletonImageRecording
from domain.recording.skeleton_recording import SkeletonRecording


class JsonRecordingRepository:
    def __init__(self, directory: str) -> None:
        self.directory = directory
        self.movement_recordings_dir = "movement_recordings"
        self.skeleton_image_recordings_dir = "skeleton_image_recordings"
        self.image_recording_suffix = "image"

    def set_directory(self, directory: str) -> None:
        os.makedirs(directory, exist_ok=True)
        self.directory = directory

    def get_movement_recordings_directory(self) -> str:
        return os.path.join(self.directory, self.movement_recordings_dir)

    def get_skeleton_image_recordings_directory(self) -> str:
        return os.path.join(self.directory, self.skeleton_image_recordings_dir)

    def get_directory_for_recording(self, recording: SkeletonRecording | SkeletonImageRecording) -> str:
        if isinstance(recording, SkeletonImageRecording):
            return self.get_skeleton_image_recordings_directory()
        return self.get_movement_recordings_directory()

    def get_directory_for_id(self, recording_id: str) -> str:
        if str(recording_id).endswith(self.image_recording_suffix):
            return self.get_skeleton_image_recordings_directory()
        return self.get_movement_recordings_directory()

    def save(self, recording: SkeletonRecording | SkeletonImageRecording) -> None:
        directory = self.get_directory_for_recording(recording)
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, f"{recording.recording_id}.json")
        tmp_path = path + ".tmp"
        with open(tmp_path, "w") as file:
            json.dump(
                asdict(recording),
                file,
                indent=2
            )
        os.replace(tmp_path, path)

    def load_skeleton_recording(self, recording_id: str) -> SkeletonRecording | None:
        raw_data = self.load_raw_recording(recording_id)
        if raw_data is None:
            return None
        try:
            return self._deserialize_recording(raw_data)
        except (KeyError, TypeError, AttributeError) as error:
            raise ValueError(f"Recording {recording_id} couldn't be deserialized. Error: {error}") from error

    def _deserialize_recording(self, raw_data: dict) -> SkeletonRecording:
        frames = raw_data.get("frames") or []
        if frames and isinstance(frames[0], dict):
            return self._deserialize_movement_recording(raw_data)
        return self._deserialize_image_recording(raw_data)

    def _deserialize_image_recording(self, raw_data: dict) -> SkeletonRecording:
        skeleton_recording = SkeletonRecording(
            recording_id=raw_data["recording_id"],
            sample_rate=raw_data["sample_rate"],
            frames=[],
            metadata=raw_data["metadata"]
        )
        for i, frame in enumerate(raw_data["frames"]):
            skeleton_frame = self._deserialize_frame(frame, i, skeleton_recording.sample_rate)
            skeleton_recording.frames.append(skeleton_frame)
        return skeleton_recording

    @staticmethod
    def _deserialize_movement_recording(raw_data: dict) -> SkeletonRecording:
        frames = []
        for raw_frame in raw_data["frames"]:
            joints = {}
            for name, joint in raw_frame["joints"].items():
                joints[name] = JointPosition(x=joint["x"], y=joint["y"], z=joint["z"],
                                             tracking_state=joint["tracking_state"])
            frames.append(SkeletonFrame(frame_number=raw_frame["frame_number"],
                                        timestamp=raw_frame["timestamp"],
                                        joints=joints))
        return SkeletonRecording(recording_id=raw_data["recording_id"],
                                 sample_rate=raw_data["sample_rate"],
                                 frames=frames,
                                 metadata=raw_data.get("metadata", {}))

    @staticmethod
    def _deserialize_frame(frame: list[dict], frame_number: int, sample_rate: float) -> SkeletonFrame:
        skeleton_frame = SkeletonFrame(
            frame_number=frame_number,
            timestamp=frame_number / sample_rate,
            joints={KinectJoints(joint_data["joint"]): JointPosition(
                x=joint_data["x"],
                y=joint_data["y"],
                z=0,
                tracking_state=2
            ) for joint_data in frame}
        )
        return skeleton_frame

    def get_recording_path(self, recording_id: str) -> str | None:
        path = os.path.join(self.get_directory_for_id(recording_id), f"{recording_id}.json")
        if os.path.exists(path):
            return path
        return None

    @staticmethod
    def _is_recording_file(path: str) -> bool:
        try:
            with open(path, "r", encoding="utf-8") as file:
                raw_data = json.load(file)
        except (OSError, ValueError):
            return False
        if "recording_id" in raw_data and "frames" in raw_data and isinstance(raw_data, dict):
            return True
        return False

    def load_raw_recording(self, recording_id: str) -> dict | None:
        path = self.get_recording_path(recording_id)
        if path is None:
            return None
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
