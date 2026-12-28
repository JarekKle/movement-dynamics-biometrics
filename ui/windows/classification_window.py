import copy
from dataclasses import dataclass, replace
from enum import Enum

from PyQt6.QtCore import Qt, QThread
from PyQt6.QtGui import QShowEvent
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget, \
    QTableWidgetItem, QAbstractItemView, QHeaderView, QTabWidget, QFormLayout, QScrollArea, QLineEdit, \
    QComboBox, QDoubleSpinBox, QSpinBox, QCheckBox, QListWidget, QListWidgetItem, QMessageBox, QApplication

from biometric.classification_config import ClassificationConfig, BodySegment, Feature, Matching
from biometric.experiment_runner import Experiment, ExperimentResult
from threads.experiment_worker import ExperimentWorker


class ExperimentStatus(Enum):
    READY = "Ready"
    QUEUED = "Queued"
    RUNNING = "Running"
    DONE = "Done"
    FAILED = "Failed"
    STOPPED = "Stopped"


@dataclass
class ExperimentEntry:
    experiment_id: int
    experiment: Experiment
    status: ExperimentStatus = ExperimentStatus.READY
    result: ExperimentResult = None
    error: str | None = None
    progress: int = 0


class ClassificationWindow(QWidget):
    def __init__(self, app_manager: "AppManager") -> None:
        super().__init__()
        self.app_manager = app_manager
        self.entries = {}                 # experiment id -> ExperimentEntry
        self.next_experiment_id = 1
        self.selected_experiment_id = None
        self.loading_form = False
        self.columns = ["Experiment name", "Movement name", "User count", "Progress"]
        self.results_names = ["Duration", "Accuracy", "EER", "EER threshold", "Predictions",
                              "Distance matrix", "Reference samples count", "Test samples count",
                              "Rejected samples count", "Skipped samples count", "Skipped users count",
                              "Confusion matrix", "Labels", "Feature names", "Standardization",
                              "Output directory", "Error"]

        layout = QVBoxLayout()
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)

        title_label = QLabel("Classification experiments")
        title_label.setStyleSheet("font-size: 18pt; font-weight: bold;")
        layout.addWidget(title_label)

        self.experiment_table = QTableWidget(0, len(self.columns))
        self.experiment_table.setHorizontalHeaderLabels(self.columns)
        self.experiment_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.experiment_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.experiment_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.experiment_table.setAlternatingRowColors(True)
        self.experiment_table.verticalHeader().setVisible(False)
        self.experiment_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.experiment_table.horizontalHeader().setStretchLastSection(True)
        self.experiment_table.selectionModel().selectionChanged.connect(self.on_selection_changed)

        self.details_tabs = QTabWidget()
        self.details_tabs.addTab(self.create_configuration_page(), "Configuration")
        results_page, self.result_labels = self.create_results_page()
        self.details_tabs.addTab(results_page, "Results")

        content_row = QHBoxLayout()
        content_row.setSpacing(20)
        content_row.addWidget(self.experiment_table, stretch=3)
        content_row.addWidget(self.details_tabs, stretch=2)
        layout.addLayout(content_row, stretch=1)

        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")
        layout.addWidget(self.status_label)

        self.btn_add = QPushButton("Add experiment")
        self.btn_add.clicked.connect(self.add_experiment)
        self.btn_copy = QPushButton("Copy experiment")
        self.btn_copy.clicked.connect(self.copy_experiment)
        self.btn_remove = QPushButton("Remove")
        self.btn_remove.clicked.connect(self.remove_experiment)
        self.btn_run = QPushButton("Run experiment")
        self.btn_run.clicked.connect(self.run_selected_experiment)
        self.btn_run_all = QPushButton("Run all")
        self.btn_run_all.clicked.connect(self.run_all_experiments)
        self.btn_stop = QPushButton("Stop")
        self.btn_stop.clicked.connect(self.stop_experiments)
        self.btn_menu = QPushButton("Menu")
        self.btn_menu.clicked.connect(self.app_manager.show_menu_window)
        bottom_row = QHBoxLayout()
        bottom_row.addWidget(self.btn_add)
        bottom_row.addWidget(self.btn_copy)
        bottom_row.addWidget(self.btn_remove)
        bottom_row.addStretch()
        bottom_row.addWidget(self.btn_run)
        bottom_row.addWidget(self.btn_run_all)
        bottom_row.addWidget(self.btn_stop)
        bottom_row.addStretch()
        bottom_row.addWidget(self.btn_menu)
        layout.addLayout(bottom_row)
        self.setLayout(layout)

        self.worker_thread = QThread()
        self.worker = ExperimentWorker(self.app_manager.create_experiment_runner())
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.run)
        self.worker.experiment_started.connect(self.on_experiment_started)
        self.worker.experiment_progress.connect(self.on_experiment_progress)
        self.worker.experiment_finished.connect(self.on_experiment_finished)
        self.worker.experiment_failed.connect(self.on_experiment_failed)
        self.worker.experiment_stopped.connect(self.on_experiment_stopped)
        self.worker.queue_empty.connect(self.on_queue_empty)
        self.worker_thread.start()
        QApplication.instance().aboutToQuit.connect(self.shutdown)

        self.show_details(None)


    def create_configuration_page(self) -> QScrollArea:
        page = QWidget()
        form = QFormLayout(page)

        self.name_input = QLineEdit()
        self.movement_input = QComboBox()
        self.movement_input.currentIndexChanged.connect(self.on_movement_changed)
        self.users_input = QListWidget()
        self.users_input.setMinimumHeight(100)
        self.users_input.setToolTip("No user checked means all users.")
        self.body_segment_input = self.create_enum_combo(BodySegment)
        self.features_input = self.create_enum_combo(Feature)
        self.sample_rate_input = self.create_double_spin(0.0, 120.0, 1.0, 1)
        self.sample_rate_input.setSpecialValueText("Original")
        self.trim_start_input = self.create_double_spin(0.0, 10.0, 0.1, 2)
        self.trim_end_input = self.create_double_spin(0.0, 10.0, 0.1, 2)
        self.smoothing_input = QSpinBox()
        self.smoothing_input.setRange(1, 15)
        self.smoothing_input.setSingleStep(2)
        self.first_frame_input = QCheckBox()
        self.standardize_input = QCheckBox()
        self.inferred_weight_input = self.create_double_spin(0.0, 1.0, 0.1, 2)
        self.bandwidth_input = self.create_double_spin(0.01, 1.0, 0.05, 2)
        self.derivative_input = QCheckBox()
        self.max_length_input = self.create_double_spin(1.0, 10.0, 0.5, 2)
        self.split_ratio_input = self.create_double_spin(0.05, 0.95, 0.05, 2)
        self.matching_input = self.create_enum_combo(Matching)
        self.k_input = QSpinBox()
        self.k_input.setRange(1, 50)
        self.threshold_input = self.create_double_spin(0.0, 1000.0, 0.1, 4)
        self.threshold_input.setSpecialValueText("None")

        form.addRow("Experiment name:", self.name_input)
        form.addRow("Movement name:", self.movement_input)
        form.addRow("Users:", self.users_input)
        form.addRow("Body segment:", self.body_segment_input)
        form.addRow("Features:", self.features_input)
        form.addRow("Desired sample rate (Hz):", self.sample_rate_input)
        form.addRow("Trim start (s):", self.trim_start_input)
        form.addRow("Trim end (s):", self.trim_end_input)
        form.addRow("Smoothing window:", self.smoothing_input)
        form.addRow("First frame comparison:", self.first_frame_input)
        form.addRow("Standardize features:", self.standardize_input)
        form.addRow("Inferred weight:", self.inferred_weight_input)
        form.addRow("Bandwidth:", self.bandwidth_input)
        form.addRow("DTW on derivatives:", self.derivative_input)
        form.addRow("Max length difference:", self.max_length_input)
        form.addRow("Split ratio:", self.split_ratio_input)
        form.addRow("Matching:", self.matching_input)
        form.addRow("K:", self.k_input)
        form.addRow("Acceptance threshold:", self.threshold_input)

        self.btn_apply = QPushButton("Apply changes")
        self.btn_apply.clicked.connect(self.apply_form)
        form.addRow(self.btn_apply)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(page)
        self.configuration_page = page
        return scroll_area

    @staticmethod
    def create_enum_combo(enum_class: type[Enum]) -> QComboBox:
        combo = QComboBox()
        for member in enum_class:
            combo.addItem(member.value, member)
        return combo

    @staticmethod
    def create_double_spin(minimum: float, maximum: float, step: float, decimals: int) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(minimum, maximum)
        spin.setSingleStep(step)
        spin.setDecimals(decimals)
        return spin

    def create_results_page(self) -> tuple[QScrollArea, dict[str, QLabel]]:
        page = QWidget()
        form = QFormLayout(page)
        labels = {}
        for name in self.results_names:
            label = QLabel("-")
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            labels[name] = label
            form.addRow(f"{name}:", label)
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(page)
        return scroll_area, labels


    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.fill_movements()

    def shutdown(self) -> None:
        if self.worker_thread.isRunning():
            self.worker.shutdown()
            self.worker_thread.quit()
            self.worker_thread.wait()


    def fill_movements(self) -> None:
        previous = self.movement_input.currentText()
        self.movement_input.blockSignals(True)
        self.movement_input.clear()
        for pattern in self.app_manager.get_movement_patterns():
            self.movement_input.addItem(pattern.movement_name)
        index = self.movement_input.findText(previous)
        if index < 0:
            index = 0
        self.movement_input.setCurrentIndex(index)
        self.movement_input.blockSignals(False)
        self.fill_users(self.movement_input.currentText(), [])

    def get_users_with_samples(self, movement_name: str) -> list[str]:
        users = set()
        for sample in self.app_manager.get_movement_samples():
            if sample.movement_name == movement_name:
                users.add(sample.username)
        return sorted(users)

    def fill_users(self, movement_name: str, checked_users: list[str]) -> None:
        self.users_input.clear()
        for user in self.get_users_with_samples(movement_name):
            item = QListWidgetItem(user)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            if user in checked_users:
                item.setCheckState(Qt.CheckState.Checked)
            else:
                item.setCheckState(Qt.CheckState.Unchecked)
            self.users_input.addItem(item)

    def on_movement_changed(self) -> None:
        if self.loading_form:
            return
        self.fill_users(self.movement_input.currentText(), [])

    @staticmethod
    def select_combo_data(combo: QComboBox, value: Enum) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def load_form(self, experiment: Experiment) -> None:
        self.loading_form = True
        config = experiment.config
        self.name_input.setText(experiment.name)
        index = self.movement_input.findText(experiment.movement_name)
        if index < 0:
            self.movement_input.addItem(experiment.movement_name)
            index = self.movement_input.count() - 1
        self.movement_input.setCurrentIndex(index)
        checked_users = []
        if experiment.users:
            checked_users = experiment.users
        self.fill_users(experiment.movement_name, checked_users)
        self.select_combo_data(self.body_segment_input, config.body_segment)
        self.select_combo_data(self.features_input, config.features)
        if config.desired_sample_rate is None:
            self.sample_rate_input.setValue(0.0)
        else:
            self.sample_rate_input.setValue(config.desired_sample_rate)
        self.trim_start_input.setValue(config.trim_start_seconds)
        self.trim_end_input.setValue(config.trim_end_seconds)
        self.smoothing_input.setValue(config.smoothing_window)
        self.first_frame_input.setChecked(config.first_frame_comparison)
        self.standardize_input.setChecked(config.standardize_features)
        self.inferred_weight_input.setValue(config.inferred_weight)
        self.bandwidth_input.setValue(config.bandwidth)
        self.derivative_input.setChecked(config.derivative_dtw)
        self.max_length_input.setValue(config.max_length_difference)
        self.split_ratio_input.setValue(config.split_ratio)
        self.select_combo_data(self.matching_input, config.matching)
        self.k_input.setValue(config.k)
        if config.acceptance_threshold is None:
            self.threshold_input.setValue(0.0)
        else:
            self.threshold_input.setValue(config.acceptance_threshold)
        self.loading_form = False

    def read_form(self) -> Experiment:
        sample_rate = self.sample_rate_input.value()
        if sample_rate == 0:
            sample_rate = None
        threshold = self.threshold_input.value()
        if threshold == 0:
            threshold = None
        config = ClassificationConfig(
            body_segment=self.body_segment_input.currentData(),
            features=self.features_input.currentData(),
            desired_sample_rate=sample_rate,
            trim_start_seconds=self.trim_start_input.value(),
            trim_end_seconds=self.trim_end_input.value(),
            smoothing_window=self.smoothing_input.value(),
            first_frame_comparison=self.first_frame_input.isChecked(),
            standardize_features=self.standardize_input.isChecked(),
            inferred_weight=self.inferred_weight_input.value(),
            bandwidth=self.bandwidth_input.value(),
            derivative_dtw=self.derivative_input.isChecked(),
            max_length_difference=self.max_length_input.value(),
            split_ratio=self.split_ratio_input.value(),
            matching=self.matching_input.currentData(),
            k=self.k_input.value(),
            acceptance_threshold=threshold
        )
        users = []
        for row in range(self.users_input.count()):
            item = self.users_input.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                users.append(item.text())
        if len(users) == 0:
            users = None
        return Experiment(
            name=self.name_input.text().strip(),
            movement_name=self.movement_input.currentText(),
            config=config,
            users=users
        )

    def validate_experiment(self, experiment: Experiment, experiment_id: int | None) -> list[str]:
        errors = experiment.config.validate_config()
        if experiment.name == "":
            errors.append("Experiment name can't be empty.")
        for entry in self.entries.values():
            if entry.experiment_id != experiment_id and entry.experiment.name == experiment.name:
                errors.append(f"Experiment named {experiment.name} already exists.")
                break
        if experiment.movement_name == "":
            errors.append("Choose a movement.")
        return errors

    def apply_form(self) -> bool:
        entry = self.get_selected_entry()
        if entry is None:
            return False
        experiment = self.read_form()
        errors = self.validate_experiment(experiment, entry.experiment_id)
        if errors:
            QMessageBox.warning(self, "Invalid experiment", "\n".join(errors))
            return False
        entry.experiment = experiment
        entry.result = None
        entry.error = None
        entry.status = ExperimentStatus.READY
        entry.progress = 0
        self.update_row(entry)
        self.show_details(entry)
        self.status_label.setText(f"Saved {experiment.name}.")
        return True

    def apply_form_if_editable(self) -> bool:
        entry = self.get_selected_entry()
        if entry is None or not self.can_run(entry):
            return True
        return self.apply_form()


    def get_selected_entry(self):
        if self.selected_experiment_id is None:
            return None
        return self.entries.get(self.selected_experiment_id)

    def find_row(self, experiment_id: int) -> int:
        for row in range(self.experiment_table.rowCount()):
            item = self.experiment_table.item(row, 0)
            if item is not None and item.data(Qt.ItemDataRole.UserRole) == experiment_id:
                return row
        return -1

    def get_user_count(self, experiment: Experiment) -> int:
        if experiment.users:
            return len(experiment.users)
        return len(self.get_users_with_samples(experiment.movement_name))

    @staticmethod
    def get_progress_text(entry: ExperimentEntry) -> str:
        if entry.status == ExperimentStatus.RUNNING:
            return f"{entry.progress}%"
        return entry.status.value

    def add_row(self, entry: ExperimentEntry) -> int:
        row = self.experiment_table.rowCount()
        self.experiment_table.insertRow(row)
        for column in range(len(self.columns)):
            self.experiment_table.setItem(row, column, QTableWidgetItem())
        self.experiment_table.item(row, 0).setData(Qt.ItemDataRole.UserRole, entry.experiment_id)
        self.update_row(entry)
        return row

    def update_row(self, entry: ExperimentEntry) -> None:
        row = self.find_row(entry.experiment_id)
        if row < 0:
            return
        values = [entry.experiment.name, entry.experiment.movement_name,
                  str(self.get_user_count(entry.experiment)), self.get_progress_text(entry)]
        for column, value in enumerate(values):
            self.experiment_table.item(row, column).setText(value)
        if entry.error:
            self.experiment_table.item(row, 3).setToolTip(entry.error)
        else:
            self.experiment_table.item(row, 3).setToolTip("")

    def on_selection_changed(self) -> None:
        selected = self.experiment_table.selectedItems()
        if not selected:
            self.show_details(None)
            return
        item = self.experiment_table.item(selected[0].row(), 0)
        self.show_details(self.entries.get(item.data(Qt.ItemDataRole.UserRole)))

    def select_row(self, row: int) -> None:
        self.experiment_table.selectRow(row)
        self.experiment_table.scrollToItem(self.experiment_table.item(row, 0))


    def create_entry(self, experiment: Experiment) -> ExperimentEntry:
        entry = ExperimentEntry(self.next_experiment_id, experiment)
        self.next_experiment_id += 1
        self.entries[entry.experiment_id] = entry
        row = self.add_row(entry)
        self.select_row(row)
        return entry

    def get_unique_name(self, base_name: str) -> str:
        names = set()
        for entry in self.entries.values():
            names.add(entry.experiment.name)
        if base_name not in names:
            return base_name
        number = 2
        while f"{base_name} {number}" in names:
            number += 1
        return f"{base_name} {number}"

    def add_experiment(self) -> None:
        if self.movement_input.count() == 0:
            QMessageBox.information(self, "No movements", "Register a movement pattern first.")
            return
        experiment = Experiment(
            name=self.get_unique_name("Experiment"),
            movement_name=self.movement_input.itemText(0),
            config=ClassificationConfig(),
            users=None
        )
        self.create_entry(experiment)
        self.status_label.setText(f"Added {experiment.name}.")

    def copy_experiment(self) -> None:
        entry = self.get_selected_entry()
        if entry is None:
            return
        experiment = copy.deepcopy(entry.experiment)
        experiment = replace(experiment, name=self.get_unique_name(f"{entry.experiment.name} copy"))
        self.create_entry(experiment)
        self.status_label.setText(f"Copied {entry.experiment.name}.")

    def remove_experiment(self) -> None:
        entry = self.get_selected_entry()
        if entry is None:
            return
        if entry.status in [ExperimentStatus.QUEUED, ExperimentStatus.RUNNING]:
            QMessageBox.information(self, "Experiment in progress", "Stop the experiment before removing it.")
            return
        row = self.find_row(entry.experiment_id)
        del self.entries[entry.experiment_id]
        self.experiment_table.removeRow(row)

    @staticmethod
    def can_run(entry: ExperimentEntry) -> bool:
        return entry.status in [ExperimentStatus.READY, ExperimentStatus.FAILED, ExperimentStatus.STOPPED]

    def queue_entry(self, entry: ExperimentEntry) -> bool:
        errors = self.validate_experiment(entry.experiment, entry.experiment_id)
        if errors:
            entry.status = ExperimentStatus.FAILED
            entry.error = " ".join(errors)
            self.update_row(entry)
            return False
        entry.status = ExperimentStatus.QUEUED
        entry.result = None
        entry.error = None
        entry.progress = 0
        self.update_row(entry)
        self.worker.enqueue(entry.experiment_id, copy.deepcopy(entry.experiment))
        return True

    def run_selected_experiment(self) -> None:
        entry = self.get_selected_entry()
        if entry is None:
            return
        if not self.can_run(entry):
            self.status_label.setText(f"{entry.experiment.name} is {entry.status.value.lower()}. Copy it to run it again.")
            return
        if not self.apply_form_if_editable():
            return
        if self.queue_entry(entry):
            self.status_label.setText(f"Queued {entry.experiment.name}.")
        self.show_details(entry)

    def run_all_experiments(self) -> None:
        if not self.apply_form_if_editable():
            return
        queued_count = 0
        for row in range(self.experiment_table.rowCount()):
            experiment_id = self.experiment_table.item(row, 0).data(Qt.ItemDataRole.UserRole)
            entry = self.entries[experiment_id]
            if self.can_run(entry) and self.queue_entry(entry):
                queued_count += 1
        self.status_label.setText(f"Queued {queued_count} experiments.")
        self.show_details(self.get_selected_entry())

    def stop_experiments(self) -> None:
        for experiment_id in self.worker.clear_queue():
            entry = self.entries.get(experiment_id)
            if entry is not None:
                entry.status = ExperimentStatus.READY
                self.update_row(entry)
        self.worker.stop_current()
        self.status_label.setText("Stopping...")
        self.show_details(self.get_selected_entry())


    def on_experiment_started(self, experiment_id: int) -> None:
        entry = self.entries.get(experiment_id)
        if entry is None:
            return
        entry.status = ExperimentStatus.RUNNING
        self.update_row(entry)
        self.status_label.setText(f"Running {entry.experiment.name}...")
        if entry.experiment_id == self.selected_experiment_id:
            self.show_details(entry)

    def on_experiment_progress(self, experiment_id: int, done: int, total: int) -> None:
        entry = self.entries.get(experiment_id)
        if entry is None or total == 0:
            return
        entry.progress = int(100 * done / total)
        self.update_row(entry)

    def on_experiment_finished(self, experiment_id: int, result: ExperimentResult) -> None:
        entry = self.entries.get(experiment_id)
        if entry is None:
            return
        entry.status = ExperimentStatus.DONE
        entry.result = result
        self.update_row(entry)
        self.status_label.setText(f"{entry.experiment.name}: accuracy {result.accuracy:.1%}, EER {result.eer:.1%}.")
        if entry.experiment_id == self.selected_experiment_id:
            self.show_details(entry)

    def on_experiment_failed(self, experiment_id: int, message: str) -> None:
        entry = self.entries.get(experiment_id)
        if entry is None:
            return
        entry.status = ExperimentStatus.FAILED
        entry.error = message
        self.update_row(entry)
        self.status_label.setText(f"{entry.experiment.name} failed: {message}")
        if entry.experiment_id == self.selected_experiment_id:
            self.show_details(entry)

    def on_experiment_stopped(self, experiment_id: int) -> None:
        entry = self.entries.get(experiment_id)
        if entry is None:
            return
        entry.status = ExperimentStatus.STOPPED
        self.update_row(entry)
        self.status_label.setText(f"{entry.experiment.name} stopped.")
        if entry.experiment_id == self.selected_experiment_id:
            self.show_details(entry)

    def on_queue_empty(self) -> None:
        self.status_label.setText(self.status_label.text() + " Queue is empty.")


    def show_details(self, entry: ExperimentEntry | None) -> None:
        if entry is None:
            self.selected_experiment_id = None
            self.configuration_page.setEnabled(False)
            self.clear_labels(self.result_labels)
            self.details_tabs.setTabEnabled(1, False)
            self.btn_copy.setEnabled(False)
            self.btn_remove.setEnabled(False)
            self.btn_run.setEnabled(False)
            return
        self.selected_experiment_id = entry.experiment_id
        self.load_form(entry.experiment)
        self.configuration_page.setEnabled(self.can_run(entry))
        self.btn_copy.setEnabled(True)
        self.btn_remove.setEnabled(True)
        self.btn_run.setEnabled(self.can_run(entry))
        if entry.result is None and entry.error is None:
            self.clear_labels(self.result_labels)
            self.details_tabs.setTabEnabled(1, False)
            self.details_tabs.setCurrentIndex(0)
            return
        self.details_tabs.setTabEnabled(1, True)
        self.show_results(entry)

    @staticmethod
    def clear_labels(labels: dict[str, QLabel]):
        for label in labels.values():
            label.setText("-")

    def show_results(self, entry: ExperimentEntry) -> None:
        self.clear_labels(self.result_labels)
        if entry.error:
            self.result_labels["Error"].setText(entry.error)
        result = entry.result
        if result is None:
            return
        correct = 0
        for prediction in result.predictions:
            if prediction["correct"]:
                correct += 1
        matrix = result.distance_matrix
        standardization = "No"
        if result.standardization:
            standardization = "Yes"
        output_directory = "-"
        if result.output_directory:
            output_directory = result.output_directory
        values = {
            "Duration": f"{result.duration_in_seconds:.2f} s",
            "Accuracy": f"{result.accuracy:.1%}",
            "EER": f"{result.eer:.1%}",
            "EER threshold": f"{result.eer_threshold:.4f}",
            "Predictions": f"{correct} of {len(result.predictions)} correct",
            "Distance matrix": f"{matrix.shape[0]} tests x {matrix.shape[1]} references",
            "Reference samples count": str(result.reference_count),
            "Test samples count": str(result.test_count),
            "Rejected samples count": str(result.rejected_count),
            "Skipped samples count": str(len(result.skipped_samples)),
            "Skipped users count": str(len(result.skipped_users)),
            "Confusion matrix": f"{len(result.labels)} x {len(result.labels) + 1}",
            "Labels": ", ".join(result.labels),
            "Feature names": f"{len(result.feature_names)} features",
            "Standardization": standardization,
            "Output directory": output_directory,
        }
        for name, value in values.items():
            self.result_labels[name].setText(value)
