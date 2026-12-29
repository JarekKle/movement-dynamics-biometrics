from abc import ABC, abstractmethod
from typing import Dict, Any
import numpy as np


class ISource(ABC):

    @abstractmethod
    def open(self) -> None:
        pass

    @abstractmethod
    def configure(self, **kwargs: Any) -> None:
        pass

    @abstractmethod
    def stop(self) -> None:
        pass

    @abstractmethod
    def start(self) -> None:
        pass

    @abstractmethod
    def close(self) -> None:
        pass

    @abstractmethod
    def is_opened(self) -> bool:
        pass

    @abstractmethod
    def is_available(self) -> bool:
        pass

    @abstractmethod
    def is_running(self) -> bool:
        pass

    @abstractmethod
    def read_body(self) -> None:
        pass

    @abstractmethod
    def read_color(self) -> None:
        pass

    @abstractmethod
    def get_color_frame(self) -> np.ndarray | None:
        pass

    @abstractmethod
    def get_body_frame(self) -> Any:
        pass

    @abstractmethod
    def update(self) -> None:
        pass

    @abstractmethod
    def joint_xyz(self, joint: Any) -> np.ndarray:
        pass

    @abstractmethod
    def count_tracked_bodies(self) -> int | None:
        pass

    @abstractmethod
    def get_joints_raw(self) -> dict | None:
        pass

    @abstractmethod
    def joints_2d(self) -> Any:
        pass

    @abstractmethod
    def get_joint_cords(self) -> dict:
        pass

    @abstractmethod
    def update_joint_cords(self) -> None:
        pass

    @abstractmethod
    def has_new_body_frame(self) -> bool:
        pass

    @abstractmethod
    def get_body_frame_timestamp(self) -> float | None:
        pass
