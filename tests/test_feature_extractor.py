import numpy as np
import pytest

from biometric.feature_extractor import FeatureExtractor
from biometric.joint_sequence import JointSequence
from domain.movement.joint_position import JointPosition
from domain.recording.skeleton_frame import SkeletonFrame


def make_frames(positions_per_frame, frame_time=1 / 30):
    frames = []
    for index, positions in enumerate(positions_per_frame):
        joints = {}
        for name, (x, y, z) in positions.items():
            joints[name] = JointPosition(x, y, z, 2)
        frames.append(SkeletonFrame(index, index * frame_time, joints))
    return frames


def test_frames_to_joint_sequence_shapes():
    frames = make_frames([{"HEAD": (0, 1, 2), "NECK": (0, 0.9, 2)}] * 10)
    sequence = FeatureExtractor.frames_to_joint_sequence(frames, ["HEAD", "NECK"])
    assert sequence.positions.shape == (10, 6)
    assert sequence.states.shape == (10, 2)


def test_missing_joint_raises():
    frames = make_frames([{"HEAD": (0, 1, 2)}] * 5)
    with pytest.raises(ValueError):
        FeatureExtractor.frames_to_joint_sequence(frames, ["HEAD", "NECK"])


def test_resample_gives_equal_time_steps():
    timestamps = np.array([0.0, 0.03, 0.07, 0.10, 0.13, 0.17, 0.20])
    sequence = JointSequence(["HEAD"], timestamps, np.zeros((7, 3)), np.full((7, 1), 2))
    resampled = FeatureExtractor.resample(sequence, 10)
    steps = np.diff(resampled.timestamps)
    assert np.allclose(steps, 0.1)


def test_smooth_keeps_constant_sequence():
    sequence = JointSequence(["HEAD"], np.arange(10) / 30, np.ones((10, 3)), np.full((10, 1), 2))
    smoothed = FeatureExtractor.smooth(sequence, 5)
    assert np.allclose(smoothed.positions, 1.0)


def test_trim_removes_start_and_end():
    timestamps = np.arange(31) / 10                # 0.0 ... 3.0 s
    sequence = JointSequence(["HEAD"], timestamps, np.zeros((31, 3)), np.full((31, 1), 2))
    trimmed = FeatureExtractor.trim(sequence, 0.5, 0.5)
    assert trimmed.timestamps[0] == pytest.approx(0.5)
    assert trimmed.timestamps[-1] == pytest.approx(2.5)


def test_velocity_of_uniform_motion_is_constant():
    from biometric.feature_sequence import FeatureSequence
    timestamps = np.arange(20) / 10
    values = (2.0 * timestamps)[:, np.newaxis]      # 2 units per second
    sequence = FeatureSequence(["x"], timestamps, values, np.ones((20, 1)))
    velocities = FeatureExtractor.compute_velocities(sequence)
    assert np.allclose(velocities.values, 2.0)