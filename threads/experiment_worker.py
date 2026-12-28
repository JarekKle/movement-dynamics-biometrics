import logging
import queue
import threading

from PyQt6.QtCore import QObject, pyqtSignal

from biometric.experiment_runner import ExperimentStopped, ExperimentRunner, Experiment

logger = logging.getLogger("movement_biometrics")


class ExperimentWorker(QObject):
    experiment_started = pyqtSignal(int)
    experiment_progress = pyqtSignal(int, int, int)       # experiment id, done comparisons, all comparisons
    experiment_finished = pyqtSignal(int, object)         # experiment id, ExperimentResult
    experiment_failed = pyqtSignal(int, str)              # experiment id, error message
    experiment_stopped = pyqtSignal(int)
    queue_empty = pyqtSignal()

    def __init__(self, experiment_runner: ExperimentRunner) -> None:
        super().__init__()
        self.experiment_runner = experiment_runner
        self.experiment_queue = queue.Queue()
        self.stop_event = threading.Event()

    def enqueue(self, experiment_id: int, experiment: Experiment) -> None:
        self.experiment_queue.put((experiment_id, experiment))

    def clear_queue(self) -> list[int]:
        removed_ids = []
        while True:
            try:
                item = self.experiment_queue.get_nowait()
            except queue.Empty:
                break
            if item is None:
                self.experiment_queue.put(None)
                break
            removed_ids.append(item[0])
        return removed_ids

    def stop_current(self) -> None:
        self.stop_event.set()

    def shutdown(self) -> None:
        self.clear_queue()
        self.stop_event.set()
        self.experiment_queue.put(None)

    def is_stop_requested(self) -> bool:
        return self.stop_event.is_set()

    def run(self) -> None:
        while True:
            item = self.experiment_queue.get()
            if item is None:
                break
            experiment_id, experiment = item
            self.stop_event.clear()
            self.experiment_started.emit(experiment_id)

            def report_progress(done, total):
                self.experiment_progress.emit(experiment_id, done, total)

            try:
                result = self.experiment_runner.run(experiment, report_progress, self.is_stop_requested)
            except ExperimentStopped:
                self.experiment_stopped.emit(experiment_id)
            except Exception as error:
                logger.exception("Experiment %s failed", experiment.name)
                self.experiment_failed.emit(experiment_id, f"{type(error).__name__}: {error}")
            else:
                self.experiment_finished.emit(experiment_id, result)
            if self.experiment_queue.empty():
                self.queue_empty.emit()
