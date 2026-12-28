from dataclasses import dataclass


@dataclass
class SkeletonImageRecording:
    recording_id: str
    sample_rate: float
    frames: list
    metadata: dict
