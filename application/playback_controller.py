import numpy as np

from application.json_recording_repository import JsonRecordingRepository
from domain.recording.skeleton_recording import SkeletonRecording
from sources.iskeleton_renderer import ISkeletonRenderer


class PlaybackController:
    def __init__(self, recording_repository: JsonRecordingRepository, skeleton_renderer: ISkeletonRenderer):
        self.recording_repository = recording_repository
        self.skeleton_renderer = skeleton_renderer
        self.skeleton_recording = None
        self.width = 1920
        self.height = 1080

    def load_recording(self, recording_id: str) -> SkeletonRecording | None:
        self.skeleton_recording = (
            self.recording_repository.load_skeleton_recording(recording_id)
        )

        return self.skeleton_recording

    def render_frame(self, frame_number: int) -> np.ndarray | None:
        if self.skeleton_recording is None:
            return None

        skeleton_frame = self.skeleton_recording.frames[frame_number]

        return self.skeleton_renderer.render_on_black_frame(
            skeleton_frame.joints
        )
