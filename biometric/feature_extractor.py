import math

import numpy as np

from application.json_recording_repository import JsonRecordingRepository
from biometric.classification_config import Feature
from biometric.feature_sequence import FeatureSequence
from biometric.joint_sequence import JointSequence
from domain.movement.iskeleton_model import ISkeletonModel
from domain.movement.kinect.kinect_skeleton_model import KinectSkeletonModel


class FeatureExtractor:
    def __init__(self, skeleton_model: ISkeletonModel, allow_inferred):
        self.model = skeleton_model
        self._joint_cords = {}
        self._joint_cords_normalized = {}
        self._angles = {}
        self._allow_inferred = allow_inferred

    def configure(self, allow_inferred):
        self._allow_inferred = allow_inferred
    def get_joint_cords_normalized(self):
        return self._joint_cords_normalized
    def update_joints(self, joints):
        self._joint_cords = joints

    # def normalize_joints_by_shoulder_distance(self):
    #     if self._joint_cords is None:
    #         return None
    #     spine_base = self._joint_cords[self.model.get_joint("spine_base")]
    #     spine_base = np.array([spine_base.x, spine_base.y])
    #     shoulder_left = self._joint_cords[self.model.get_joint("shoulder_left")]
    #     shoulder_left = np.array([shoulder_left.x, shoulder_left.y])
    #     shoulder_right = self._joint_cords[self.model.get_joint("shoulder_right")]
    #     shoulder_right = np.array([shoulder_right.x, shoulder_right.y])
    #     if spine_base is None or shoulder_left is None or shoulder_right is None:
    #         return None
    #
    #     width = np.linalg.norm(shoulder_right - shoulder_left)
    #     if width == 0:
    #         return
    #     normalized = {}
    #
    #     for j, joint in enumerate(self._joint_cords):
    #         pos = np.array([joint.x, joint.y])
    #         normalized[j] = (pos - spine_base) / width
    #
    #     return normalized
    def is_joint_tracked(self, joint):
        return joint[1] == 2
    def is_joint_inferred(self, joint):
        return joint[1] == 1
    def is_joint_not_tracked(self, joint):
        return joint[1] == 0
    def is_joint_allowed(self, joint):
        if self._allow_inferred:
            return self.is_joint_inferred(joint) or self.is_joint_tracked(joint)
        else:
            return self.is_joint_tracked(joint)
    def normalize_joints_by_shoulder_distance(self):
        if self._joint_cords is None:
            return None
        if len(self._joint_cords) == 0:
            return None
        spine_base = self.joint_xyz(self._joint_cords[self.model.get_joint("spine_base")]) # joint has structure [[x, y, z], tracked_state]
        shoulder_left = self.joint_xyz(self._joint_cords[self.model.get_joint("shoulder_left")])
        shoulder_right = self.joint_xyz(self._joint_cords[self.model.get_joint("shoulder_right")])
        if spine_base is None or shoulder_left is None or shoulder_right is None:
            return None

        width = np.linalg.norm(shoulder_right - shoulder_left)
        if width == 0:
            return
        normalized = {}

        for j, pos in self._joint_cords.items():
            if self.is_joint_allowed(pos):

                joint_pos = self.joint_xyz(pos)
                normalized[j] = (joint_pos - spine_base) / width

        self._joint_cords_normalized = normalized

    def angle_3d(self, a: [float,float,float], b: [float,float,float], c: [float,float,float]) -> float:
        ba = np.array(a) - np.array(b)
        bc = np.array(c) - np.array(b)

        dot = np.dot(ba, bc)
        norm = np.linalg.norm(ba) * np.linalg.norm(bc)

        if norm == 0:
            return 0.0

        cos_angle = np.clip(dot / norm, -1.0, 1.0)
        angle = math.degrees(math.acos(cos_angle))
        return angle

    def joint_in_range(self, joint, x, y, z, x_range, y_range, z_range):

        self.normalize_joints_by_shoulder_distance()

        joint_xyz = self._joint_cords_normalized.get(joint)

        if joint_xyz is None:
            return False

        target = np.array([x, y, z])
        margin = np.array([x_range, y_range, z_range])

        diff = np.abs(joint_xyz - target)

        return np.all(diff <= margin)

    def joint_xyz(self, joint):
        joint_coords = joint[0] # joint has structure [[x, y, z], tracking_state]
        return np.array([
            joint_coords[0],
            joint_coords[1],
            joint_coords[2]
        ])

    def calculate_angles(self):
        if not self._joint_cords:
            return None
        if len(self._joint_cords) == 0:
            return None
        angles = {}
        for angle, (j1, j2, j3) in self.model.get_angles().items():
            j1_cords = self._joint_cords[j1]
            j2_cords = self._joint_cords[j2]
            j3_cords = self._joint_cords[j3]

            if self.is_joint_allowed(j1_cords) and self.is_joint_allowed(j2_cords) and self.is_joint_allowed(j3_cords):
                p1 = self.joint_xyz(j1_cords)
                p2 = self.joint_xyz(j2_cords)
                p3 = self.joint_xyz(j3_cords)
                ang = self.angle_3d(p1, p2, p3)
            else:
                ang = "Untracked"
            angles[angle] = ang
        self._angles = angles
    def get_angles(self):
        return self._angles

    @staticmethod
    def frames_to_joint_sequence(frames, joint_names):
        for name in joint_names:
            if not isinstance(name, str):
                raise TypeError(f"Joint names must be strings, got {name}.")
        if len(frames) == 0:
            raise ValueError("Recording has no frames.")
        missing = set()
        frame_count = len(frames)
        timestamps = np.empty(frame_count)
        positions = np.empty((frame_count, len(joint_names) * 3))
        states = np.zeros((frame_count, len(joint_names)))
        for i, frame in enumerate(frames):
            timestamps[i] = frame.timestamp
            for j, name in enumerate(joint_names):
                joint = frame.joints.get(str(name))
                if joint is None:
                    positions[i, 3*j:3*j+3] = np.nan
                    missing.add(name)
                    continue
                positions[i, 3 * j] = joint.x
                positions[i, 3 * j + 1] = joint.y
                positions[i, 3 * j + 2] = joint.z
                states[i, j] = joint.tracking_state
        if missing:
            raise ValueError(f"Joints missing in the recording: {', '.join(missing)}.")
        return JointSequence(
            joint_names=joint_names,
            timestamps=timestamps,
            positions=positions,
            states=states
        )

    @staticmethod
    def trim(joint_sequence, start_seconds, end_seconds):
        if start_seconds == 0.0 and end_seconds == 0.0:
            return JointSequence(
                joint_names=joint_sequence.joint_names,
                timestamps=joint_sequence.timestamps,
                positions=joint_sequence.positions.copy(),
                states=joint_sequence.states
            )
        timestamps = joint_sequence.timestamps
        if len(timestamps) < 2:
            raise ValueError("Recording has fewer than 2 frames.")
        first_timestamp = timestamps[0]
        last_timestamp = timestamps[-1]

        start_index = None
        for i in range(len(timestamps)):
            if timestamps[i] - first_timestamp >= start_seconds:
                start_index = i
                break
        end_index = None
        for i in range(len(timestamps) - 1, -1, -1):
            if last_timestamp - timestamps[i] >= end_seconds:
                end_index = i + 1
                break
        if start_index is None or end_index is None or end_index - start_index < 2:
            raise ValueError("Recording is too short after trimming.")
        return JointSequence(
            joint_names=joint_sequence.joint_names,
            timestamps=timestamps[start_index:end_index],
            positions=joint_sequence.positions[start_index:end_index],
            states=joint_sequence.states[start_index:end_index]
        )

    @staticmethod
    def resample(joint_sequence, sample_rate):
        timestamps = joint_sequence.timestamps
        positions = joint_sequence.positions
        states = joint_sequence.states
        if len(timestamps)<2:
            raise ValueError("Recording has fewer than 2 frames.")
        new_timestamps = np.arange(timestamps[0], timestamps[-1] + 1e-9, 1.0 / sample_rate)
        new_positions = np.empty((len(new_timestamps), positions.shape[1]))
        for column in range(positions.shape[1]):
            new_positions[:, column] = np.interp(new_timestamps, timestamps, positions[:, column])

        new_states = np.empty((len(new_timestamps), states.shape[1]))
        for i in range(len(new_timestamps)):
            nearest = np.argmin(np.abs(timestamps - new_timestamps[i]))
            new_states[i] = states[nearest]
        return JointSequence(
            joint_names=joint_sequence.joint_names,
            timestamps=new_timestamps,
            positions=new_positions,
            states=new_states
        )

    @staticmethod
    def smooth(joint_sequence, window_size):
        if window_size <= 1:
            return JointSequence(
                joint_names=joint_sequence.joint_names,
                timestamps=joint_sequence.timestamps,
                positions=joint_sequence.positions.copy(),
                states=joint_sequence.states
            )
        if window_size % 2 == 0:
            raise ValueError("Smoothing window must have an odd number of frames.")
        half = window_size // 2
        positions = joint_sequence.positions
        frame_count = len(positions)
        smoothed = np.empty(positions.shape, dtype=float)
        for i in range(frame_count):
            start = max(0, i - half)
            end = min(frame_count, i + half + 1)
            smoothed[i] = positions[start:end].mean(axis=0)
        return JointSequence(
            joint_names=joint_sequence.joint_names,
            timestamps=joint_sequence.timestamps,
            positions=smoothed,
            states=joint_sequence.states
        )

    def normalize_positions(self, joint_sequence, first_frame_comparison=True):
        joint_names = joint_sequence.joint_names
        spine_base = self.model.get_joint("spine_base").name
        shoulder_left = self.model.get_joint("shoulder_left").name
        shoulder_right = self.model.get_joint("shoulder_right").name
        for name in (spine_base, shoulder_left, shoulder_right):
            if name not in joint_names:
                raise ValueError(f"Joint {name} needed for normalization is not in the recording.")
        frame_count = len(joint_sequence.timestamps)
        joint_count = len(joint_names)

        positions = joint_sequence.positions.reshape(frame_count, joint_count, 3)

        spine_base_position = positions[:, joint_names.index(spine_base)]
        if first_frame_comparison:
            base = spine_base_position[0]
        else:
            base = spine_base_position[:, np.newaxis, :]
        shoulder_distance = (positions[:, joint_names.index(shoulder_right)]
                            - positions[:, joint_names.index(shoulder_left)])
        shoulder_width = np.median(np.linalg.norm(shoulder_distance, axis=1))
        if shoulder_width < 0.05:
            raise ValueError("Shoulder width is close to zero.")
        normalized = (positions - base) / shoulder_width
        return JointSequence(
            joint_names=joint_sequence.joint_names,
            timestamps=joint_sequence.timestamps,
            positions=normalized.reshape(frame_count, joint_count * 3),
            states=joint_sequence.states
        )

    @staticmethod
    def joint_weights(states, inferred_weight):
        weights = np.zeros(states.shape)
        weights[states == 2] = 1.0
        weights[states == 1] = inferred_weight
        return weights

    def positions_as_features(self, joint_sequence, inferred_weight):
        feature_names = []
        for name in joint_sequence.joint_names:
            feature_names.append(f"{name}.x")
            feature_names.append(f"{name}.y")
            feature_names.append(f"{name}.z")

        joint_weights = self.joint_weights(joint_sequence.states, inferred_weight)
        coordinate_weights = np.repeat(joint_weights, 3, axis=1)

        return FeatureSequence(
            feature_names=feature_names,
            timestamps=joint_sequence.timestamps,
            values=joint_sequence.positions.copy(),
            weights=coordinate_weights
        )
    def compute_angles(self, joint_sequence, inferred_weight):
        joint_names = joint_sequence.joint_names
        frame_count = len(joint_sequence.timestamps)
        positions = joint_sequence.positions.reshape(frame_count, len(joint_names), 3)
        joint_weights = self.joint_weights(joint_sequence.states, inferred_weight)

        angle_names = []
        angle_columns = []
        weight_columns = []
        for angle_name, (j1, j2, j3) in self.model.get_angles().items():
            if j1.name not in joint_names or j2.name not in joint_names or j3.name not in joint_names:
                continue
            j1_index = joint_names.index(j1.name)
            j2_index = joint_names.index(j2.name)
            j3_index = joint_names.index(j3.name)

            vector_a = positions[:, j1_index] - positions[:, j2_index]
            vector_c = positions[:, j3_index] - positions[:, j2_index]
            dot = np.sum(vector_a * vector_c, axis=1)
            lengths = np.linalg.norm(vector_a, axis=1) * np.linalg.norm(vector_c, axis=1)
            cos_angle = dot / np.maximum(lengths, 0.0001)
            angle = np.arccos(np.clip(cos_angle, -1.0, 1.0))

            weight = np.minimum(joint_weights[:, j1_index], joint_weights[:, j2_index])
            weight = np.minimum(weight, joint_weights[:, j3_index])

            angle_names.append(angle_name)
            angle_columns.append(angle)
            weight_columns.append(weight)

        if not angle_names:
            raise ValueError("None of the defined angles can be computed from the selected joints.")
        return FeatureSequence(
            feature_names=angle_names,
            timestamps=joint_sequence.timestamps,
            values=np.column_stack(angle_columns),
            weights=np.column_stack(weight_columns)
        )
    @staticmethod
    def compute_velocities(feature_sequence):
        velocities = np.gradient(feature_sequence.values, feature_sequence.timestamps, axis=0)
        names = []
        for name in feature_sequence.feature_names:
            names.append(f"{name}.velocity")
        return FeatureSequence(
            feature_names=names,
            timestamps=feature_sequence.timestamps,
            values=velocities,
            weights=feature_sequence.weights.copy()
        )
    @staticmethod
    def combine_features(first, second):
        return FeatureSequence(
            feature_names=first.feature_names + second.feature_names,
            timestamps=first.timestamps,
            values=np.hstack([first.values, second.values]),
            weights=np.hstack([first.weights, second.weights])
        )

    @staticmethod
    def select_joints(joint_sequence, joint_names):
        joint_columns = []
        state_columns = []
        for name in joint_names:
            joint_index = joint_sequence.joint_names.index(name)
            joint_columns.extend([3 * joint_index, 3 * joint_index + 1, 3 * joint_index + 2])
            state_columns.append(joint_index)
        return JointSequence(
            joint_names=list(joint_names),
            timestamps=joint_sequence.timestamps,
            positions=joint_sequence.positions[:, joint_columns],
            states=joint_sequence.states[:, state_columns]
        )

    def build_features(self, recording, joint_names, config):
        requires_normalization = [Feature.NORMALIZED_POSITIONS, Feature.POSITION_VELOCITIES]
        requires_velocities = [Feature.ANGLE_VELOCITIES, Feature.POSITION_VELOCITIES]
        requires_combining = [Feature.ANGLES_AND_VELOCITIES]
        new_joint_names = list(joint_names)
        if config.features in requires_normalization:
            for name in [self.model.get_joint("spine_base").name, self.model.get_joint("shoulder_left").name,
                self.model.get_joint("shoulder_right").name]:
                if name not in joint_names:
                    new_joint_names.append(name)
        joint_sequence = self.frames_to_joint_sequence(recording.frames, new_joint_names)
        joint_sequence = self.trim(joint_sequence, config.trim_start_seconds, config.trim_end_seconds)
        if config.desired_sample_rate is not None:
            joint_sequence = self.resample(joint_sequence, config.desired_sample_rate)
        joint_sequence = self.smooth(joint_sequence, config.smoothing_window)
        if config.features in requires_normalization:
            joint_sequence = self.normalize_positions(joint_sequence, config.first_frame_comparison)
            joint_sequence = self.select_joints(joint_sequence, joint_names)
            feature_sequence = self.positions_as_features(joint_sequence, config.inferred_weight)
        else:
            feature_sequence = self.compute_angles(joint_sequence, config.inferred_weight)
        if config.features in requires_velocities:
            feature_sequence = self.compute_velocities(feature_sequence)
        elif config.features in requires_combining:
            feature_sequence = self.combine_features(feature_sequence, self.compute_velocities(feature_sequence))
        return feature_sequence

if __name__ == '__main__':
    repo = JsonRecordingRepository("..\\recordings")
    model = KinectSkeletonModel()
    fe = FeatureExtractor(model, True)
    skeleton = repo.load_skeleton_recording("0c99b627-bcb4-4356-adee-0162dedea590")
    array = fe.frames_to_joint_sequence(skeleton.frames, skeleton.metadata.get("joints", []))
    print(array.positions.shape)
    # array = fe.trim(array, 0.5, 0.5)
    array = fe.resample(array, 20)
    array = fe.smooth(array, 3)
    array = fe.compute_angles(array, 0.7)
    vel = fe.compute_velocities(array)
    # array = fe.normalize_positions(array, True)
    print(vel.values)