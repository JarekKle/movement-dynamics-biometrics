from PyQt6.QtWidgets import QApplication

from application import app_paths
from application.app_config import ConfigRepository
from biometric.feature_extractor_mock import FeatureExtractorMock
from generators.mock_frames_generator import MockFramesGenerator
from domain.movement.kinect.kinect_skeleton_model import KinectSkeletonModel
from sources.kinect.kinect_source import KinectSource
from sources.source_registry import SourceRegistry
from application.app_manager import AppManager
from ui.theme import apply_dark_theme

import traceback
from PyQt6.QtWidgets import QMessageBox

def handle_exception(exc_type, exc_value, exc_tb):
    traceback.print_exception(exc_type, exc_value, exc_tb)
    QMessageBox.critical(None, "Unexpected error", f"{exc_type.__name__}: {exc_value}")

def start_kinect():
    kinect = KinectSource()
    kinect.open()


def tracefunc(frame, event, arg, indent=[0]):
    if event == "call":
        indent[0] += 2
        print("-" * indent[0] + "> call function", frame.f_code.co_name)
    elif event == "return":
        print("<" + "-" * indent[0], "exit function", frame.f_code.co_name)
        indent[0] -= 2
    return tracefunc


import sys

# sys.setprofile(tracefunc)
def start_window():
    app = QApplication(sys.argv)
    apply_dark_theme(app)
    window = AppManager(ConfigRepository(str(app_paths.get_config_path())))
    window.show()
    window.showMaximized()
    sys.excepthook = handle_exception
    app.exec()


def test_feature_extractor():
    model = KinectSkeletonModel()
    generator = MockFramesGenerator(model)
    feature_extractor = FeatureExtractorMock(model)
    frames = generator.generate_mock_frames(5)
    FeatureExtractorMock._joint_cords = frames[0]
    print(feature_extractor.normalize_joints_by_shoulder_distance())

if __name__ == "__main__":
    # test_feature_extractor()
    start_window()