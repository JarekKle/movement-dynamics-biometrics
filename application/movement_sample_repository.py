import json
import logging
import os
from dataclasses import asdict
from datetime import datetime

from domain.recording.movement_sample import MovementSample
from domain.recording.skeleton_image_recording import SkeletonImageRecording
from domain.recording.skeleton_recording import SkeletonRecording

logger = logging.getLogger("movement_biometrics")


class MovementSampleRepository:
    def __init__(self, directory: str) -> None:
        self.directory = directory
        self.index_file_name = "movement_samples.json"

    def set_directory(self, directory: str) -> None:
        self.directory = directory

    def get_index_path(self) -> str:
        return os.path.join(self.directory, self.index_file_name)

    def is_index_exist(self) -> bool:
        return os.path.exists(self.get_index_path())

    def load_samples(self) -> list[MovementSample]:
        path = self.get_index_path()
        if not os.path.exists(path):
            return []
        try:
            with open(path, "r", encoding="utf-8") as file:
                raw_data = json.load(file)
                samples = []
                for raw_sample in raw_data.get("samples", []):
                    sample = MovementSample(
                        recording_id=raw_sample["recording_id"],
                        movement_name=raw_sample.get("movement_name", ""),
                        username=raw_sample.get("username", ""),
                        recording_file=raw_sample["recording_file"],
                        image_recording_file=raw_sample["image_recording_file"],
                        session_id=raw_sample.get("session_id", ""),
                        sample_index=raw_sample.get("sample_index", 0),
                        frame_count=raw_sample.get("frame_count", 0),
                        recorded_at=raw_sample.get("recorded_at", ""),
                    )
                    samples.append(sample)
            return samples
        except (OSError, TypeError, AttributeError, json.JSONDecodeError, KeyError) as error:
            raise ValueError(f"Movement sample index cannot be read: {error}")

    def add_samples(self, new_samples: list[MovementSample]) -> None:
        samples = self.load_samples()
        known_ids = set()
        for sample in samples:
            known_ids.add(sample.recording_id)
        for sample in new_samples:
            if sample.recording_id not in known_ids:
                samples.append(sample)
                known_ids.add(sample.recording_id)
        self.save_samples(samples)

    def save_samples(self, samples: list[MovementSample]) -> None:
        os.makedirs(self.directory, exist_ok=True)
        path = self.get_index_path()
        tmp_path = path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as file:
            json.dump({"samples": [asdict(sample) for sample in samples]},
                      file, indent=2, ensure_ascii=False)
        os.replace(tmp_path, path)

    def get_summary(self) -> dict:
        samples = self.load_samples()
        last_session = None
        for sample in samples:
            try:
                recorded_time = datetime.fromisoformat(sample.recorded_at)
            except (TypeError, ValueError):
                continue
            if last_session is None:
                last_session = recorded_time
            else:
                last_session = max(last_session, recorded_time)
        return {
            "samples": len(samples),
            "users": len({sample.username for sample in samples}),
            "last_session": last_session
        }

    @staticmethod
    def get_sample_from_recording(recording: SkeletonRecording, skeleton_image_recording: SkeletonImageRecording,
                                  recorded_time: str | None = None) -> MovementSample:
        metadata = recording.metadata or {}
        return MovementSample(
            recording_id=recording.recording_id,
            movement_name=metadata.get("movement_name", ""),
            username=metadata.get("username", ""),
            recording_file=f"{recording.recording_id}.json",
            image_recording_file=f"{skeleton_image_recording.recording_id}.json",
            session_id=metadata.get("session_id", ""),
            sample_index=metadata.get("sample_index", 0),
            frame_count=len(recording.frames),
            recorded_at=recorded_time or datetime.now().isoformat(timespec="seconds"),
        )

    def remake_sample_file_from_recordings(self, recording_directories: list[str]) -> int:
        samples = []
        for directory in recording_directories:
            if not os.path.isdir(directory):
                continue
            for name in os.listdir(directory):
                if not name.endswith(".json") or name.endswith("image.json"):
                    continue
                path = os.path.join(directory, name)
                try:
                    with open(path, "r", encoding="utf-8") as file:
                        raw_data = json.load(file)
                except (OSError, ValueError):
                    continue
                if not isinstance(raw_data, dict):
                    continue
                metadata = raw_data.get("metadata") or {}
                if metadata.get("action") != "RECREATE":
                    continue
                recording_id = raw_data.get("recording_id", name[:-len(".json")])
                frames = raw_data.get("frames") or []
                recorded_at = datetime.fromtimestamp(os.path.getmtime(path)).isoformat(timespec="seconds")
                samples.append(MovementSample(
                    recording_id=recording_id,
                    movement_name=metadata.get("movement_name", ""),
                    username=metadata.get("username", ""),
                    recording_file=f"{recording_id}.json",
                    image_recording_file=f"{recording_id}image.json",
                    session_id=metadata.get("session_id", ""),
                    sample_index=metadata.get("sample_index", 0),
                    frame_count=len(frames),
                    recorded_at=recorded_at,
                ))
        self.save_samples(samples)
        logger.info("Movement sample index rebuilt from recordings: %d samples", len(samples))
        return len(samples)
