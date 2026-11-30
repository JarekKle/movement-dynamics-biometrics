from dataclasses import dataclass


@dataclass
class MovementSample:
    recording_id: str
    movement_name: str
    username: str
    recording_file: str
    image_recording_file: str
    session_id: str = ""
    sample_index: int = 0
    frame_count: int = 0
    recorded_at: str = ""
