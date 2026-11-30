import sys

from application import app_paths

if sys.stdout is None or sys.stderr is None:
    _console = open(app_paths.get_log_path().parent / "console.log", "a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = _console
    if sys.stderr is None:
        sys.stderr = _console


import logging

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
import sys

import traceback

logger = logging.getLogger("movement_biometrics")
def handle_exception(exc_type, exc_value, exc_tb):
    logger.error("Unhandled exception", exc_info=(exc_type, exc_value, exc_tb))
    traceback.print_exception(exc_type, exc_value, exc_tb)
    from PyQt6.QtWidgets import QMessageBox
    if QApplication.instance() is not None:
        QMessageBox.critical(None, "Unexpected error",
                             f"{exc_type.__name__}: {exc_value}\n\nDetails: {app_paths.get_log_path()}")
def start_kinect():
    kinect = KinectSource()
    kinect.open()

def setup_logging():
    handler = logging.FileHandler(app_paths.get_log_path(), encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.info("Started. Data directory: %s", app_paths.data_dir())


def start_window():
    setup_logging()
    sys.excepthook = handle_exception
    app = QApplication(sys.argv)
    apply_dark_theme(app)
    window = AppManager(ConfigRepository(str(app_paths.get_config_path())))
    window.show()
    window.showFullScreen()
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