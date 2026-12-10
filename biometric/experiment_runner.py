import logging
import time
from dataclasses import dataclass

import numpy as np

from application.json_recording_repository import JsonRecordingRepository
from application.movement_sample_repository import MovementSampleRepository
from biometric.classification_config import ClassificationConfig
from biometric.feature_extractor import FeatureExtractor
from biometric.feature_sequence import FeatureSequence
from domain.recording.movement_sample import MovementSample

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
@dataclass
class PreparedSample:
    sample: MovementSample
    features: FeatureSequence
class ExperimentRunner:
    def __init__(self, recording_repository: JsonRecordingRepository, sample_repository: MovementSampleRepository,
                 feature_extractor: FeatureExtractor, output_directory: str):
        self.recording_repository = recording_repository
        self.sample_repository = sample_repository
        self.feature_extractor = feature_extractor
        self.output_directory = output_directory

    def run(self, experiment: Experiment, progress_callback=None, stop=None):
        start = time.perf_counter()
        config = experiment.config
        samples = self.select_samples(experiment)
        joint_names = self.get_joint_names(experiment.movement_name, config.body_segment)
        prepared_samples, skipped_samples = self.prepare_samples(samples, joint_names, config)
        reference_samples, test_samples, missing_users = self.split_samples(prepared_samples, config.split_ratio)
        references = []
        for sample in reference_samples:
            try:
                references.append(self.load_sequence(sample, config))
            except (FileNotFoundError, ValueError) as error:
                logger.warning("Sample %s skipped: %s", sample.sample.recording_id, error)
        tests = []
        for sample in test_samples:
            try:
                tests.append(self.load_sequence(sample,config))
            except (FileNotFoundError, ValueError) as error:
                logger.warning("Sample %s skipped: %s", sample.sample.recording_id, error)
        if config.standardize_features:
            self.standardize(references, tests)
        matrix = self.compute_distance_matrix(tests,references,config, progress_callback, stop)
        evaluation = self.evaluate(matrix, tests, references, config)
        result = ExperimentResult(
            experiment=experiment,
            distance_matrix=matrix,
            duration_in_seconds=time.perf_counter()-start,
            **evaluation
        )
        self.save_results(result, tests, references)
        return result

    def select_samples(self, experiment: Experiment):
        users = experiment.users
        if users is not None and not isinstance(users, (list, tuple, set)):
            raise TypeError(f"Experiment users must be a list of names, got {users!r}.")
        samples = self.sample_repository.load_samples()
        movement_name = experiment.movement_name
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
            raise ValueError(f"No samples of movement {experiment.movement_name} for specified users.")
        if not accept_all_users:
            missing_users = set(users) - found_users
            if missing_users:
                raise ValueError(f"No samples of movement {experiment.movement_name}"
                                 f" for users {','.join(missing_users)}.")
        movement_samples.sort(key=lambda sample: (sample.recorded_at, sample.sample_index))
        return movement_samples
    def split_samples(self, prepared_samples: list[PreparedSample], split_ratio):
        if not (split_ratio > 0 and split_ratio < 1):
            raise ValueError(f"Split ratio must be in range (0,1). Got {split_ratio}.")
        reference_samples = []
        test_samples = []
        samples_per_user = {}
        reference_counts = {}
        skipped_users = []
        uses_per_user = {}
        for prepared_sample in prepared_samples:
            samples_per_user[prepared_sample.sample.username] = samples_per_user.get(prepared_sample.sample.username, 0) + 1
        for user, count in samples_per_user.items():
            if count < 2:
                skipped_users.append(user)
                continue
            reference_count = round(count * split_ratio)
            reference_counts[user] = min(max(1, reference_count), count-1)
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

    def prepare_samples(self, samples, joint_names, config):
        prepared_samples = []
        skipped = []
        for sample in samples:
            try:
                prepared_samples.append(self.load_sequence(sample, joint_names, config))
            except (FileNotFoundError, ValueError) as error:
                skipped.append({"recording_id": sample.recording_id, "username": sample.username,
                                "reason": str(error)})
            return prepared_samples, skipped

    def load_sequence(self, sample, joint_names, config):
        recording = self.recording_repository.load_skeleton_recording(sample.recording_id)
        if recording is None:
            raise FileNotFoundError(f"Couldn't find the file for recording with id {sample.recording_id}.")
        features = self.feature_extractor.build_features(recording, joint_names, config)
        return PreparedSample(
            sample=sample,
            features=features
        )
    def compute_distance_matrix(self, tests, references, config, progress_callback=None, stop=None):
        pass
    def classify(self, distances, users, config):
        pass
    def evaluate(self, distance_matrix, tests, references, config):
        pass
    def save_results(self, result, tests, references):
        pass

    def get_joint_names(self, movement_name, body_segment):
        pass