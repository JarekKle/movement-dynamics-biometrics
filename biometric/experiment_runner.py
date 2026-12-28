import logging
import time
from typing import Callable
from dataclasses import dataclass, field, replace

import numpy as np
from biometric.classification_config import ClassificationConfig, BodySegment, Matching, Feature
from biometric.dynamic_time_warping import dtw_distance
from biometric.feature_extractor import FeatureExtractor
from biometric.feature_sequence import FeatureSequence
from domain.movement.kinect.kinect_skeleton_model import KinectSkeletonModel
from domain.recording.movement_sample import MovementSample
from biometric.metrics import accuracy, confusion_matrix, equal_error_rate
from application.json_recording_repository import JsonRecordingRepository
from application.movement_sample_repository import MovementSampleRepository
from application.movement_pattern_repository import MovementPatternRepository

logger = logging.getLogger("movement_biometrics")


@dataclass
class Experiment:
    name: str
    movement_name: str
    config: ClassificationConfig
    users: list[str] | None = None


@dataclass
class MovementSequence:
    movement_sample: MovementSample
    features: np.ndarray
    weights: np.ndarray


@dataclass
class ExperimentResult:
    experiment: Experiment
    accuracy: float
    eer: float
    eer_threshold: float
    predictions: list[dict]
    distance_matrix: np.ndarray
    duration_in_seconds: float
    reference_count: int = 0
    test_count: int = 0
    rejected_count: int = 0
    skipped_samples: list[dict] = field(default_factory=list)
    skipped_users: list[str] = field(default_factory=list)
    confusion_matrix: list[list[int]] = field(default_factory=list)
    labels: list[str] = field(default_factory=list)
    feature_names: list[str] = field(default_factory=list)
    standardization: dict | None = None
    output_directory: str | None = None


@dataclass
class PreparedSample:
    sample: MovementSample
    features: FeatureSequence


class ExperimentStopped(Exception):
    pass


class ExperimentRunner:
    def __init__(self, recording_repository: JsonRecordingRepository, sample_repository: MovementSampleRepository,
                 pattern_repository: MovementPatternRepository, feature_extractor: FeatureExtractor,
                 output_directory: str) -> None:
        self.recording_repository = recording_repository
        self.sample_repository = sample_repository
        self.pattern_repository = pattern_repository
        self.feature_extractor = feature_extractor
        self.output_directory = output_directory

        self.body_segment_parts = {
            BodySegment.UPPER_BODY: ["Spine", "Left arm", "Left hand", "Right arm", "Right hand"],
            BodySegment.LOWER_BODY: ["Left leg", "Left foot", "Right leg", "Right foot"]
        }
        self.body_segment_extra_joints = {
            BodySegment.LOWER_BODY: ["SPINE_BASE"]
        }

    def run(self, curr_experiment: Experiment,
            progress_callback: Callable[[int, int], None] | None = None,
            stop: Callable[[], bool] | None = None) -> ExperimentResult:
        start = time.perf_counter()
        config = curr_experiment.config
        errors = config.validate_config()
        if errors:
            raise ValueError(f"Invalid configuration: {', '.join(errors)}")
        samples = self.select_samples(curr_experiment)
        joint_names = self.get_joint_names(curr_experiment.movement_name, config.body_segment)
        prepared_samples, skipped_samples = self.prepare_samples(samples, joint_names, config)
        reference_samples, test_samples, skipped_users = self.split_samples(prepared_samples, config.split_ratio)
        if len(reference_samples) == 0 or len(test_samples) == 0:
            if skipped_samples:
                raise ValueError(
                    f"Not enough samples. Every user needs at least 2. {len(skipped_samples)} samples were skipped.")
            else:
                raise ValueError(f"Not enough samples. Every user needs at least 2.")

        standardization = None
        if config.standardize_features:
            reference_samples, test_samples, standardization = self.standardize(reference_samples, test_samples)
        matrix = self.compute_distance_matrix(test_samples, reference_samples, config, progress_callback, stop)
        evaluation = self.evaluate(matrix, test_samples, reference_samples, config)
        curr_result = ExperimentResult(
            experiment=curr_experiment,
            distance_matrix=matrix,
            duration_in_seconds=time.perf_counter() - start,
            feature_names=list(reference_samples[0].features.feature_names),
            standardization=standardization,
            skipped_samples=skipped_samples,
            skipped_users=skipped_users,
            reference_count=len(reference_samples),
            test_count=len(test_samples),
            **evaluation
        )
        curr_result.output_directory = self.save_results(curr_result, test_samples, reference_samples)
        return curr_result

    def select_samples(self, curr_experiment: Experiment) -> list[MovementSample]:
        users = curr_experiment.users
        if users is not None and not isinstance(users, (list, tuple, set)):
            raise TypeError(f"Experiment users must be a list of names, got {users!r}.")
        samples = self.sample_repository.load_samples()
        movement_name = curr_experiment.movement_name
        movement_samples = []
        found_users = set()
        accept_all_users = users is None or len(users) == 0
        for sample in samples:
            if sample.movement_name != movement_name:
                continue
            if accept_all_users or sample.username in users:
                movement_samples.append(sample)
                found_users.add(sample.username)
        if len(movement_samples) == 0:
            raise ValueError(f"No samples of movement {curr_experiment.movement_name} for specified users.")
        if not accept_all_users:
            missing_users = set(users) - found_users
            if missing_users:
                raise ValueError(f"No samples of movement {curr_experiment.movement_name}"
                                 f" for users {','.join(missing_users)}.")
        movement_samples.sort(key=lambda curr_sample: (curr_sample.recorded_at, curr_sample.sample_index))
        return movement_samples

    @staticmethod
    def split_samples(prepared_samples: list[PreparedSample], split_ratio: float) \
            -> tuple[list[PreparedSample], list[PreparedSample], list[str]]:
        if not 0 < split_ratio < 1:
            raise ValueError(f"Split ratio must be in range (0,1). Got {split_ratio}.")
        reference_samples = []
        test_samples = []
        samples_per_user = {}
        reference_counts = {}
        skipped_users = []
        uses_per_user = {}
        for prepared_sample in prepared_samples:
            samples_per_user[prepared_sample.sample.username] = samples_per_user.get(prepared_sample.sample.username,
                                                                                     0) + 1
        for user, count in samples_per_user.items():
            if count < 2:
                skipped_users.append(user)
                continue
            reference_count = round(count * split_ratio)
            reference_counts[user] = min(max(1, reference_count), count - 1)
        for prepared_sample in prepared_samples:
            user = prepared_sample.sample.username
            if user not in reference_counts:
                continue
            if uses_per_user.get(user, 0) < reference_counts[user]:
                reference_samples.append(prepared_sample)
            else:
                test_samples.append(prepared_sample)
            uses_per_user[user] = uses_per_user.get(user, 0) + 1
        return reference_samples, test_samples, skipped_users

    def prepare_samples(self, samples: list[MovementSample], joint_names: list[str], config: ClassificationConfig)\
            -> tuple[list[PreparedSample], list[dict]]:
        prepared_samples = []
        skipped = []
        for curr_sample in samples:
            try:
                prepared_samples.append(self.load_sequence(curr_sample, joint_names, config))
            except (FileNotFoundError, ValueError) as error:
                skipped.append({"recording_id": curr_sample.recording_id, "username": curr_sample.username,
                                "reason": str(error)})
                logger.warning("Sample %s skipped, error: %s", curr_sample.recording_id, error)
        return prepared_samples, skipped

    def load_sequence(self, sample: MovementSample, joint_names: list[str],
                      config: ClassificationConfig) -> PreparedSample:
        recording = self.recording_repository.load_skeleton_recording(sample.recording_id)
        if recording is None:
            raise FileNotFoundError(f"Couldn't find the file for recording with id {sample.recording_id}.")
        built_features = self.feature_extractor.build_features(recording, joint_names, config)
        return PreparedSample(
            sample=sample,
            features=built_features
        )

    def compute_distance_matrix(self, test_samples: list[PreparedSample], reference_samples: list[PreparedSample],
                                config: ClassificationConfig,
                                progress_callback: Callable[[int, int], None] | None = None,
                                stop: Callable[[], bool] | None = None) -> np.ndarray:
        matrix = np.full((len(test_samples), len(reference_samples)), np.inf)
        total_count = len(test_samples) * len(reference_samples)
        done = 0
        for i, test in enumerate(test_samples):
            if stop is not None and stop():
                raise ExperimentStopped("Experiment was stopped.")
            test_duration = self.get_sample_duration(test)
            for j, reference in enumerate(reference_samples):
                reference_duration = self.get_sample_duration(reference)
                if self.get_length_difference(test_duration, reference_duration) <= config.max_length_difference:
                    matrix[i, j] = dtw_distance(test.features.values, reference.features.values,
                                                config.bandwidth, test.features.weights,
                                                reference.features.weights, config.derivative_dtw)
                done += 1
            if progress_callback is not None:
                progress_callback(done, total_count)
        return matrix

    @staticmethod
    def get_sample_duration(sample: PreparedSample) -> float:
        return float(sample.features.timestamps[-1] - sample.features.timestamps[0])

    @staticmethod
    def get_length_difference(duration_a: float, duration_b: float) -> float:
        if duration_a <= 0 or duration_b <= 0:
            raise ValueError("Couldn't read recording duration.")
        a_division = duration_a / duration_b
        b_division = duration_b / duration_a

        if a_division > b_division:
            return a_division
        return b_division

    @staticmethod
    def classify(distances: np.ndarray, users: list[str], config: ClassificationConfig)\
            -> tuple[str | None, float, float, dict[str, float]]:
        distances_per_user = {}
        for i in range(len(distances)):
            distances_per_user.setdefault(users[i], []).append(float(distances[i]))
        scores = {}
        for user, user_distances in distances_per_user.items():
            if config.matching == Matching.MEAN:
                non_infinite = [distance for distance in user_distances if np.isfinite(distance)]
                if non_infinite:
                    scores[user] = float(np.mean(non_infinite))
                else:
                    scores[user] = float("inf")
            elif config.matching in [Matching.MIN, Matching.KNN]:
                scores[user] = min(user_distances)
        predicted = 0
        if config.matching == Matching.KNN:
            ordered_indexes = np.argsort(distances)
            votes = {}
            vote_distances = {}
            for index in ordered_indexes[0:config.k]:
                if not np.isfinite(distances[index]):
                    break
                user = users[index]
                votes[user] = votes.get(user, 0) + 1
                vote_distances[user] = vote_distances.get(user, 0.0) + float(distances[index])
            if votes:
                predicted = min(votes, key=lambda curr_user: (-votes[curr_user], vote_distances[curr_user]))
            else:
                predicted = min(scores, key=scores.get)
        elif config.matching in [Matching.MIN, Matching.MEAN]:
            predicted = min(scores, key=scores.get)
        best_distance = scores[predicted]
        other_scores = [score for user, score in scores.items() if user != predicted]
        if other_scores:
            margin = min(other_scores) - best_distance
        else:
            margin = float("inf")
        if config.acceptance_threshold is not None:
            if config.acceptance_threshold < best_distance:
                predicted = None
        return predicted, best_distance, margin, scores

    def evaluate(self, distance_matrix: np.ndarray, tests: list[PreparedSample],
                 references: list[PreparedSample], config: ClassificationConfig) -> dict:
        reference_users = []
        true_labels = []
        predicted_labels = []
        genuine_scores = []
        impostor_scores = []
        predictions = []
        for reference in references:
            user = reference.sample.username
            reference_users.append(user)
        labels = sorted(set(reference_users))
        for i, test in enumerate(tests):
            true_user = test.sample.username
            predicted, distance, margin, scores = self.classify(distance_matrix[i], reference_users, config)
            true_labels.append(true_user)
            predicted_labels.append(predicted)
            for user, score in scores.items():
                if user == true_user:
                    genuine_scores.append(score)
                else:
                    impostor_scores.append(score)
            predictions.append({
                "recording_id": test.sample.recording_id,
                "true_user": true_user,
                "predicted_user": predicted,
                "distance": distance,
                "margin": margin,
                "correct": predicted == true_user,
            })
        acc = accuracy(true_labels, predicted_labels)
        eer, eer_threshold = equal_error_rate(genuine_scores, impostor_scores)
        conf_matrix = confusion_matrix(true_labels, predicted_labels, labels)
        rejected_count = 0
        for predicted in predicted_labels:
            if predicted is None:
                rejected_count += 1
        return {
            "accuracy": acc,
            "eer": eer,
            "eer_threshold": eer_threshold,
            "confusion_matrix": conf_matrix,
            "rejected_count": rejected_count,
            "predictions": predictions,
            "labels": labels,
        }

    def get_joint_names(self, movement_name: str, body_segment: BodySegment) -> list[str]:
        pattern = None
        for movement in self.pattern_repository.load_patterns():
            if movement.movement_name == movement_name:
                pattern = movement
                break
        if pattern is None:
            raise ValueError(f"Couldn't find a pattern named {movement_name}.")
        all_joint_names = []
        curr_model = self.feature_extractor.model
        for joint in curr_model.get_joints():
            all_joint_names.append(joint.name)
        if pattern.joints:
            pattern_joints = set(pattern.joints)
        else:
            pattern_joints = set(all_joint_names)

        if body_segment == BodySegment.WHOLE_BODY:
            segment_joints = set(all_joint_names)
        else:
            segment_joints = set(self.body_segment_extra_joints.get(body_segment, []))
            curr_segment = curr_model.get_segment_joints_map()
            for body_part in self.body_segment_parts[body_segment]:
                for joint in curr_segment[body_part]:
                    segment_joints.add(joint.name)

        joint_names = []
        for curr_name in all_joint_names:
            if curr_name in pattern_joints and curr_name in segment_joints:
                joint_names.append(curr_name)
        if not joint_names:
            raise ValueError(
                f"Couldn't determine any joints for body segment {body_segment.value} in movement {movement_name}.")
        return joint_names

    def save_results(self, result_samples: ExperimentResult, test_samples: list[PreparedSample],
                     references: list[PreparedSample]) -> str:
        return ""

    @staticmethod
    def standardize(reference_samples: list[PreparedSample], test_samples: list[PreparedSample])\
            -> tuple[list[PreparedSample], list[PreparedSample], dict]:
        feature_names = reference_samples[0].features.feature_names
        for prepared_sample in reference_samples + test_samples:
            if prepared_sample.features.feature_names != feature_names:
                raise ValueError(
                    f"Sample {prepared_sample.sample.recording_id} has different features than the other ones.")
        reference_values = []
        for prepared_sample in reference_samples:
            reference_values.append(prepared_sample.features.values)
        all_values = np.vstack(reference_values)
        mean = all_values.mean(axis=0)
        centered = all_values - mean

        scale = np.ones(len(feature_names))
        group_scales = {}
        for group in ["value", "velocity"]:
            cols = []
            for index, feature_name in enumerate(feature_names):
                feature_group = "velocity" if feature_name.endswith(".velocity") else "value"
                if feature_group == group:
                    cols.append(index)
            if not cols:
                continue
            group_std = float(np.sqrt(np.mean(centered[:, cols] ** 2)))
            if group_std == 0:
                group_std = 1.0
            scale[cols] = group_std
            group_scales[group] = group_std

        standardized_references = []
        for prepared in reference_samples:
            values = (prepared.features.values - mean) / scale
            standardized_references.append(replace(prepared, features=replace(prepared.features, values=values)))
        standardized_tests = []
        for prepared in test_samples:
            values = (prepared.features.values - mean) / scale
            standardized_tests.append(replace(prepared, features=replace(prepared.features, values=values)))

        statistics = {"feature_names": list(feature_names), "mean": mean.tolist(), "group_scales": group_scales}
        return standardized_references, standardized_tests, statistics

    @staticmethod
    def print_test_result(curr_result: ExperimentResult) -> list:
        print(f"=====EXPERIMENT {curr_result.experiment.name}=====\n"
              f"Time (s): {curr_result.duration_in_seconds:.2f}\n"
              f"Parameters:\n"
              f"\tSample rate: {curr_result.experiment.config.desired_sample_rate},"
              f"\n\tFeatures: {curr_result.experiment.config.features.value},\n"
              f"\tSegment: {curr_result.experiment.config.body_segment.value},"
              f"\n\tDerivative DTW: {curr_result.experiment.config.derivative_dtw},\n"
              f"\tSplit ratio: {curr_result.experiment.config.split_ratio},"
              f"\n\tInferred weight: {curr_result.experiment.config.inferred_weight}\n"
              f"Results:\n"
              f"\t\tAccuracy: {curr_result.accuracy:.4f}\n"
              f"\t\tEER: {curr_result.eer:.4f}\n"
              f"===END OF EXPERIMENT===")
        return [curr_result.experiment.name,
                curr_result.duration_in_seconds,
                curr_result.experiment.config.desired_sample_rate,
                curr_result.experiment.config.features.value,
                curr_result.experiment.config.body_segment.value,
                curr_result.experiment.config.derivative_dtw,
                curr_result.experiment.config.split_ratio,
                curr_result.experiment.config.inferred_weight,
                curr_result.accuracy,
                curr_result.eer]


if __name__ == "__main__":
    from application.json_recording_repository import JsonRecordingRepository
    from application.movement_pattern_repository import MovementPatternRepository
    from application.movement_sample_repository import MovementSampleRepository

    json_repo = JsonRecordingRepository("..\\recordings")
    sample_repo = MovementSampleRepository("..\\recordings")
    pattern_repo = MovementPatternRepository("..\\recordings")
    model = KinectSkeletonModel()
    fe = FeatureExtractor(model, True)
    er = ExperimentRunner(json_repo, sample_repo, pattern_repo, fe, "idk")
    names = ["raising arms", "full squat", "jumping jacks", "hand circle", "right hand wave", "disco dance"]
    sample_rates = [5, 10, 15, 20]
    features = [Feature.NORMALIZED_POSITIONS,
                Feature.ANGLES,
                Feature.POSITION_VELOCITIES,
                Feature.ANGLE_VELOCITIES,
                Feature.ANGLES_AND_VELOCITIES]
    segments = [BodySegment.UPPER_BODY,
                BodySegment.LOWER_BODY,
                BodySegment.WHOLE_BODY]
    derivatives = [True, False]
    split_ratios = [0.2, 0.4, 0.6, 0.8]
    inferred_weights = [0, 0.2, 0.4, 0.6, 1]

    classification_config = ClassificationConfig(
        features=Feature.NORMALIZED_POSITIONS
    )

    experiment = Experiment(
        name="test",
        movement_name="jumping jacks",
        config=classification_config,
        users=None
    )
    results = []
    for name in names:
        experiment = replace(experiment, name=f"NAME {name}")
        experiment = replace(experiment, movement_name=name)
        result = er.run(experiment)
        results.append(er.print_test_result(result))
    experiment = Experiment(
        name="test",
        movement_name="jumping jacks",
        config=classification_config,
        users=None
    )
    # for sample_rate in sample_rates:
    #     experiment = replace(experiment, name=f"SAMPLE RATE {sample_rate}")
    #     experiment.config = replace(experiment.config, desired_sample_rate=sample_rate)
    #     result = er.run(experiment)
    #     results.append(er.print_test_result(result))
    # experiment = Experiment(
    #     name="test",
    #     movement_name="jumping jacks",
    #     config=classification_config,
    #     users=None
    # )
    # for feature in features:
    #     experiment = replace(experiment, name=f"FEATURE {feature.value}")
    #     experiment.config = replace(experiment.config, features=feature)
    #     result = er.run(experiment)
    #     results.append(er.print_test_result(result))
    # experiment = Experiment(
    #     name="test",
    #     movement_name="jumping jacks",
    #     config=classification_config,
    #     users=None
    # )
    # for segment in segments:
    #     experiment = replace(experiment, name=f"SEGMENT {segment.value}")
    #     experiment.config = replace(experiment.config, body_segment=segment)
    #     result = er.run(experiment)
    #     results.append(er.print_test_result(result))
    # experiment = Experiment(
    #     name="test",
    #     movement_name="jumping jacks",
    #     config=classification_config,
    #     users=None
    # )
    # for derivative in derivatives:
    #     experiment = replace(experiment, name=f"{'DERIVATIVE' if derivative else 'NON-DERIVATIVE'}")
    #     experiment.config = replace(experiment.config, derivative_dtw=derivative)
    #     result = er.run(experiment)
    #     results.append(er.print_test_result(result))
    # experiment = Experiment(
    #     name="test",
    #     movement_name="jumping jacks",
    #     config=classification_config,
    #     users=None
    # )
    # for split_ratio in split_ratios:
    #     experiment = replace(experiment, name=f"SPLIT RATIO {split_ratio}")
    #     experiment.config = replace(experiment.config, split_ratio=split_ratio)
    #     result = er.run(experiment)
    #     results.append(er.print_test_result(result))
    # experiment = Experiment(
    #     name="test",
    #     movement_name="jumping jacks",
    #     config=classification_config,
    #     users=None
    # )
    # for inferred_weight in inferred_weights:
    #     experiment = replace(experiment, name=f"INFERRED WEIGHT {inferred_weight}")
    #     experiment.config = replace(experiment.config, inferred_weight=inferred_weight)
    #     result = er.run(experiment)
    #     results.append(er.print_test_result(result))
    #     print(f"=====EXPERIMENT {result.experiment.name}=====\n"
    #           f"Time (s): {result.duration_in_seconds:.2f}\n"
    #           f"Parameters:\n"
    #           f"\tSample rate: {result.experiment.config.desired_sample_rate},\n\tFeatures: {result.experiment.config.features.value},\n"
    #           f"\tSegment: {result.experiment.config.body_segment.value},\n\tDerivative DTW: {result.experiment.config.derivative_dtw},\n"
    #           f"\tSplit ratio: {result.experiment.config.split_ratio},\n\tInferred weight: {result.experiment.config.inferred_weight}\n"
    #           f"Results:\n"
    #           f"\t\tAccuracy: {result.accuracy:.4f}\n"
    #           f"\t\tEER: {result.eer:.4f}\n"
    #           f"\t\tFAR: {result.far:.4f}\n"
    #           f"\t\tFRR: {result.frr:.4f}\n"
    #           f"===END OF EXPERIMENT===\n\n")
    # print("EXPERIMENT\tTIME\tSAMPLE RATE\tFEATURES\tSEGMENT\tDERIVATIVE\tSPLIT RATIO\tINFERRED\tACCURACY\tEER\tFAR\tFRR")
    # for result in results:
    #     for data in result:
    #         print(f"{data}\t", end="")
    #     print("\n")
