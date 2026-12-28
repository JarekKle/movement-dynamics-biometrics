from biometric.feature_extractor import FeatureExtractor
from domain.movement.iskeleton_model import ISkeletonModel


class BiometricSystem:
    def __init__(self, skeleton_model: ISkeletonModel, allow_inferred: bool) -> None:
        self.feature_extractor = FeatureExtractor(skeleton_model, allow_inferred)
    def normalize_joints_by_shoulder_distance(self, joints: dict) -> None:
        self.feature_extractor.update_joints(joints)
        self.feature_extractor.normalize_joints_by_shoulder_distance()
    def calculate_angles(self, joints: dict) -> None:
        self.feature_extractor.update_joints(joints)
        self.feature_extractor.calculate_angles()
    def get_angles(self) -> dict:
        return self.feature_extractor.get_angles()
    def get_joint_cords_normalized(self) -> dict:
        return self.feature_extractor.get_joint_cords_normalized()

    def set_allow_inferred(self, allow_inferred: bool) -> None:
        self.feature_extractor.configure(allow_inferred)
