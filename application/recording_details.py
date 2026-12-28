from dataclasses import dataclass, field



@dataclass
class RecordingDetails:
    recording_id: str
    sample_rate: float = 0.0
    frame_count: int = 0
    recording_duration: float = 0.0
    action: str = ""
    movement_name: str = ""
    username: str = ""
    joints: list = field(default_factory=list)
    session_id: str = ""
    sample_index: int = 0
    sample_count: int = 0
    pattern_recording_file: str = ""
    actual_sample_rate: float = 0.0
    tracked_ratio: float | None = None
    inferred_ratio: float | None = None
    not_tracked_ratio: float | None = None

    @staticmethod
    def get_state_ratio(state: int, state_counter: dict[int, int]) -> float | None:
        all_states = sum(state_counter.values())
        if all_states:
            return state_counter[state] / all_states
        else:
            return None

    @staticmethod
    def raw_data_to_class(raw_data: dict) -> "RecordingDetails":
        metadata = raw_data.get("metadata") or {}
        frames = raw_data.get("frames") or []
        timestamps = []
        state_counter = {
            0: 0,
            1: 0,
            2: 0
        }
        for frame in frames:
            if not isinstance(frame, dict):
                continue
            timestamp = frame.get("timestamp")
            if isinstance(timestamp, (int, float)):
                timestamps.append(timestamp)
            joints = frame.get("joints") or {}
            for joint in joints.values():
                state = joint.get("tracking_state")
                if state in state_counter:
                    state_counter[state] += 1

        if len(timestamps) > 1:
            duration = timestamps[-1] - timestamps[0]
        else:
            duration = 0
        if duration > 0:
            actual_sample_rate = (len(timestamps) - 1) / duration
        else:
            actual_sample_rate = 0

        return RecordingDetails(
            recording_id=raw_data.get("recording_id", ""),
            sample_rate=raw_data.get("sample_rate", 0.0),
            frame_count=len(frames),
            recording_duration=duration,
            action=metadata.get("action", ""),
            movement_name=metadata.get("movement_name", ""),
            username=metadata.get("username") or "",
            joints=list(metadata.get("joints", [])),
            session_id=metadata.get("session_id", ""),
            sample_index=metadata.get("sample_index", 0),
            sample_count=metadata.get("sample_count", 0),
            pattern_recording_file=metadata.get("pattern_recording_file", ""),
            actual_sample_rate=actual_sample_rate,
            tracked_ratio=RecordingDetails.get_state_ratio(2, state_counter),
            inferred_ratio=RecordingDetails.get_state_ratio(1, state_counter),
            not_tracked_ratio=RecordingDetails.get_state_ratio(0, state_counter),
        )
