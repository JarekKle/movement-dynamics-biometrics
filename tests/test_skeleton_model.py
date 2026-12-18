import pytest

from biometric.experiment_runner import ExperimentRunner
from domain.movement.kinect.kinect_joints import KinectJoints
from domain.movement.kinect.kinect_skeleton_model import KinectSkeletonModel


@pytest.fixture
def model():
    return KinectSkeletonModel()


def test_kinect_v2_has_25_unique_joints():
    joints = KinectJoints.get_joints()
    values = set()
    for joint in joints:
        values.add(int(joint))
    assert len(joints) == 25
    assert len(values) == 25


def test_every_joint_has_a_lookup_name(model):
    for joint in model.get_joints():
        assert model.get_joint(joint.name.lower()) == joint


def test_unknown_joint_name_returns_none(model):
    assert model.get_joint("tail") is None


def test_translation_map_covers_every_joint_once(model):
    translated = list(model.get_joint_translation_map().values())
    assert len(translated) == 25
    assert set(translated) == set(model.get_joints())


def test_every_joint_belongs_to_exactly_one_segment(model):
    seen = []
    for segment_joints in model.get_segment_joints_map().values():
        for joint in segment_joints:
            seen.append(joint)
    assert len(seen) == len(set(seen))
    assert set(seen) == set(model.get_joints())


def test_bones_connect_existing_and_different_joints(model):
    all_joints = set(model.get_joints())
    bones = model.get_bones()
    assert len(bones) == 24              # a tree of 25 joints has 24 bones
    for start, end in bones:
        assert start in all_joints
        assert end in all_joints
        assert start != end


def test_angles_use_three_different_joints(model):
    angles = model.get_angles()
    assert len(angles) > 0
    for name, (first, vertex, last) in angles.items():
        assert len({first, vertex, last}) == 3, name


def test_body_segments_used_in_experiments_exist_in_model(model):
    segments = model.get_segment_joints_map()
    runner = ExperimentRunner(None, None, None, None, "")
    for parts in runner.body_segment_parts.values():
        for part in parts:
            assert part in segments, part
    for extra_joints in runner.body_segment_extra_joints.values():
        for name in extra_joints:
            assert name in KinectJoints.__members__, name

def test_generate_joint_selection_map_generates_all_trues(model):
    map = model.generate_joint_selection_map()
    joint_count = len(map.keys())
    true_count = sum(map.values())
    assert joint_count == true_count


def test_joint_selection_map_has_all_joints(model):
    map = model.generate_joint_selection_map()
    joints = model.get_joints()
    assert len(map.keys()) == len(joints)


def test_bone_translation_map_matches_segments(model):
    bone_map = model.get_bones_translation_map()
    assert set(bone_map.keys()) == set(model.get_segment_joints_map().keys())