import sys
from types import TracebackType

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
from sources.kinect.kinect_source import KinectSource
from ui.app_manager import AppManager
from ui.theme import apply_dark_theme
import sys

import traceback

logger = logging.getLogger("movement_biometrics")


def handle_exception(exc_type: type[BaseException], exc_value: BaseException,
                     exc_tb: TracebackType | None) -> None:
    logger.error("Unhandled exception", exc_info=(exc_type, exc_value, exc_tb))
    traceback.print_exception(exc_type, exc_value, exc_tb)
    from PyQt6.QtWidgets import QMessageBox
    if QApplication.instance() is not None:
        QMessageBox.critical(None, "Unexpected error",
                             f"{exc_type.__name__}: {exc_value}\n\nDetails: {app_paths.get_log_path()}")


def start_kinect() -> None:
    kinect = KinectSource()
    kinect.open()


def setup_logging() -> None:
    handler = logging.FileHandler(app_paths.get_log_path(), encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.info("Started. Data directory: %s", app_paths.data_dir())


def start_window() -> None:
    setup_logging()
    sys.excepthook = handle_exception
    app = QApplication(sys.argv)
    apply_dark_theme(app)
    window = AppManager(ConfigRepository(str(app_paths.get_config_path())))
    window.show()
    window.showFullScreen()
    app.exec()


if __name__ == "__main__":
    start_window()
