import os
import shutil
import sys
import tempfile
from pathlib import Path

APP_NAME = "MovementBiometrics"
APP_DISPLAY_NAME = "Movement Dynamics Biometrics"
APP_VERSION = "1.0.0"
PROJECT_ROOT = Path(__file__).resolve().parent.parent

def resource_path(relative):
    base = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT))
    return base / relative


def application_dir():
    if getattr(sys, "frozen", False) or hasattr(sys, "_MEIPASS"):
        return Path(sys.executable).resolve().parent
    return PROJECT_ROOT

def user_data_dir():
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(base) / APP_NAME

def _is_writable(dir):
    try:
        dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryFile(dir=dir):
            pass
        return True
    except OSError:
        return False

def _copy_config_data(source, target):
    try:
        if (source / "config.json").is_file():
            shutil.copy2(source / "config.json", target / "config.json")
        if (source / "recordings").is_dir():
            shutil.copytree(source / "recordings", target / "recordings", dirs_exist_ok=True)
    except OSError:
        pass

def get_config_path():
    return data_dir() / "config.json"


def get_log_path():
    path = data_dir() / "logs" / "app.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def data_dir():
    preferred = application_dir()
    if _is_writable(preferred):
        return preferred
    fallback = user_data_dir()
    is_new = not fallback.exists()
    fallback.mkdir(parents=True, exist_ok=True)
    if is_new:
        _copy_config_data(preferred, fallback)
    return fallback

def resolve_data_path(path):
    path = Path(path)
    return path if path.is_absolute() else data_dir() / path

def to_config_path(path):
    path = Path(path).resolve()
    try:
        return str(path.relative_to(data_dir().resolve()))
    except ValueError:
        return str(path)
