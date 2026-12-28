import os

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QShowEvent, QHideEvent
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QSizePolicy, QLabel, \
    QComboBox, QLineEdit, QAbstractItemView, QHeaderView, QGroupBox, QFormLayout, QTableWidget, \
    QTableWidgetItem

from application.recording_details import RecordingDetails
from ui.camera_label import CameraLabel
from ui.skeleton_playbak_player import SkeletonPlaybackPlayer


class DataBrowseWindow(QWidget):
    def __init__(self, app_manager: "AppManager") -> None:
        super().__init__()
        self.app_manager = app_manager
        self.selected_recording_id = None
        self.columns = ["Movement", "User", "Session", "Sample", "Frames", "Recorded at"]
        self.detail_names = ["Movement", "User", "Type", "Session", "Sample", "Recorded joints", "Frames",
                             "Duration", "Sample rate", "Tracking quality", "Recording id"]
        layout = QVBoxLayout()
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)

        title_label = QLabel("Browse data")
        title_label.setStyleSheet("font-size: 18pt; font-weight: bold;")
        layout.addWidget(title_label)

        filter_row = QHBoxLayout()
        self.data_type_input = QComboBox()
        self.data_type_input.addItems(["Samples", "Movement patterns"])
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search...")
        self.movement_filter = QComboBox()
        self.user_filter = QComboBox()
        self.count_label = QLabel()
        self.count_label.setObjectName("statusLabel")
        filter_row.addWidget(self.data_type_input)
        filter_row.addWidget(self.search_input, stretch=2)
        filter_row.addWidget(self.movement_filter, stretch=1)
        filter_row.addWidget(self.user_filter, stretch=1)
        filter_row.addWidget(self.count_label)
        layout.addLayout(filter_row)

        self.sample_table = QTableWidget(0, len(self.columns))
        self.sample_table.setHorizontalHeaderLabels(self.columns)
        self.sample_table.setSortingEnabled(True)
        self.sample_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.sample_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.sample_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.sample_table.setAlternatingRowColors(True)
        self.sample_table.verticalHeader().setVisible(False)
        self.sample_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.sample_table.horizontalHeader().setStretchLastSection(True)
        self.sample_table.selectionModel().selectionChanged.connect(self.on_selection_changed)

        details_box = QGroupBox("Details")
        details_layout = QVBoxLayout(details_box)
        self.details_form = QFormLayout()
        self.detail_labels = {}
        for name in self.detail_names:
            label = QLabel("-")
            label.setWordWrap(True)
            self.detail_labels[name] = label
            self.details_form.addRow(f"{name}:", label)
        details_layout.addLayout(self.details_form)

        self.preview_label = CameraLabel()
        self.preview_label.setObjectName("cameraView")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumSize(240, 135)
        self.preview_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        details_layout.addWidget(self.preview_label, stretch=1)

        self.player = SkeletonPlaybackPlayer(self.app_manager.skeleton_renderer, parent=self)
        self.player.frame_ready.connect(self.preview_label.update_frame)

        self.btn_open_location = QPushButton("Open file location")
        self.btn_open_location.clicked.connect(self.open_file_location)
        details_layout.addWidget(self.btn_open_location)

        content_row = QHBoxLayout()
        content_row.setSpacing(20)
        content_row.addWidget(self.sample_table, stretch=3)
        content_row.addWidget(details_box, stretch=2)
        layout.addLayout(content_row, stretch=1)

        self.btn_refresh = QPushButton("Refresh")
        self.btn_refresh.clicked.connect(self.refresh_data)
        self.btn_menu = QPushButton("Menu")
        self.btn_menu.clicked.connect(self.app_manager.show_menu_window)
        bottom_row = QHBoxLayout()
        bottom_row.addWidget(self.btn_refresh)
        bottom_row.addStretch()
        bottom_row.addWidget(self.btn_menu)
        layout.addLayout(bottom_row)
        self.setLayout(layout)

        self.data_type_input.currentIndexChanged.connect(self.refresh_data)
        self.search_input.textChanged.connect(self.apply_filters)
        self.movement_filter.currentIndexChanged.connect(self.apply_filters)
        self.user_filter.currentIndexChanged.connect(self.apply_filters)

        self.show_details(None)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.refresh_data()

    def hideEvent(self, event: QHideEvent) -> None:
        self.player.stop()
        super().hideEvent(event)

    def refresh_data(self) -> None:
        self.show_details(None)
        error_message = None
        try:
            rows = self.load_rows()
        except ValueError as error:
            rows = []
            error_message = str(error)

        self.sample_table.setSortingEnabled(False)
        self.sample_table.setRowCount(0)
        if len(rows) > 0:
            for values, recording_id, image_recording_id in rows:
                self.add_row(values, recording_id, image_recording_id)
        self.sample_table.setSortingEnabled(True)
        self.fill_filter(self.movement_filter, "All movements", 0)
        self.fill_filter(self.user_filter, "All users", 1)
        self.user_filter.setEnabled(self.data_type_input.currentText() == "Samples")
        self.apply_filters()
        if error_message:
            self.count_label.setText(error_message)

    def on_selection_changed(self) -> None:
        selected = self.sample_table.selectedItems()
        if not selected:
            self.show_details(None)
            return
        item = self.sample_table.item(selected[0].row(), 0)
        recording_id = item.data(Qt.ItemDataRole.UserRole)
        image_recording_id = item.data(Qt.ItemDataRole.UserRole + 1, )
        try:
            details = self.app_manager.get_recording_details(recording_id)
        except (FileNotFoundError, ValueError) as error:
            self.show_details(None, str(error))
            return
        self.show_details(details)
        self.play(image_recording_id)

    def load_rows(self) -> list[tuple[list, str, str | None]]:

        rows = []
        if self.data_type_input.currentText() == "Samples":
            for sample in self.app_manager.get_movement_samples():
                values = [sample.movement_name, sample.username, sample.session_id[:8], sample.sample_index,
                          sample.frame_count, sample.recorded_at.replace("T", " ")]
                if sample.image_recording_file:
                    image_id = os.path.splitext(sample.image_recording_file)[0]
                    rows.append((values, sample.recording_id, image_id))
        else:
            for pattern in self.app_manager.get_movement_patterns():
                values = [pattern.movement_name, "", "", "", pattern.frame_count,
                          pattern.registered_at.replace("T", " ")]
                if pattern.image_recording_file:
                    image_id = os.path.splitext(pattern.image_recording_file)[0]
                    recording_id = os.path.splitext(pattern.recording_file)[0]
                    rows.append((values, recording_id, image_id))
        return rows

    def add_row(self, values: list, recording_id: str, image_recording_id: str | None) -> None:
        row = self.sample_table.rowCount()
        self.sample_table.insertRow(row)
        for column, value in enumerate(values):
            item = QTableWidgetItem()
            item.setData(Qt.ItemDataRole.DisplayRole, value)
            self.sample_table.setItem(row, column, item)
        first_item = self.sample_table.item(row, 0)
        first_item.setData(Qt.ItemDataRole.UserRole, recording_id)
        first_item.setData(Qt.ItemDataRole.UserRole + 1, image_recording_id)

    def show_details(self, details: RecordingDetails | None, message: str = "Select a recording") -> None:
        self.player.stop()
        if details is None:
            self.btn_open_location.setEnabled(False)
            self.selected_recording_id = None
            for label in self.detail_labels.values():
                label.setText("-")
            self.preview_label.clear()
            self.preview_label.setText(message)
            return
        self.btn_open_location.setEnabled(True)
        self.selected_recording_id = details.recording_id
        if details.action == "RECREATE":
            is_sample = True
        else:
            is_sample = False
        if is_sample:
            record_type = "Sample"
            sample = f"({details.sample_index}/{details.sample_count}"
        else:
            record_type = "Movement pattern"
            sample = "-"
        if details.tracked_ratio is None:
            quality = "-"
        else:
            quality = (f"{details.tracked_ratio:.0%} tracked, {details.inferred_ratio:.0%} inferred, "
                       f"{details.not_tracked_ratio:.0%} not tracked")
        all_joints = len(self.app_manager.skeleton_model.get_joints())
        if details.joints:
            self.detail_labels["Recorded joints"].setToolTip(", ".join(details.joints))
        else:
            self.detail_labels["Recorded joints"].setToolTip("")
        if details.actual_sample_rate is None:
            self.detail_labels["Sample rate"].setText(f"configured {details.sample_rate:g} Hz")
        else:
            self.detail_labels["Sample rate"].setText(
                f"{details.actual_sample_rate:.1f} Hz recorded (configured {details.sample_rate:g} Hz)")

        if not details.joints:
            joints = "-"
        else:
            joints = f"{len(details.joints)} of {all_joints} joints."
        self.detail_labels["Recording id"].setText(details.recording_id)
        self.detail_labels["Sample rate"].setText(
            f"{details.actual_sample_rate:.1f} Hz recorded (configured {details.sample_rate:g} Hz)")
        self.detail_labels["Frames"].setText(str(details.frame_count))
        self.detail_labels["Duration"].setText(f"{details.recording_duration:.2f} s")
        self.detail_labels["Movement"].setText(details.movement_name or "-")
        self.detail_labels["User"].setText(details.username or "-")
        self.detail_labels["Type"].setText(record_type)
        self.detail_labels["Session"].setText(details.session_id or "-")
        self.detail_labels["Sample"].setText(sample)
        self.detail_labels["Recorded joints"].setText(joints)
        self.detail_labels["Recorded joints"].setToolTip(", ".join(details.joints))
        self.detail_labels["Tracking quality"].setText(quality)

    def open_file_location(self) -> None:
        if self.selected_recording_id is None:
            return
        path = self.app_manager.recording_repository.get_recording_path(self.selected_recording_id)
        QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(path)))

    def play(self, image_recording_id: str | None) -> None:
        if image_recording_id is None:
            self.preview_label.clear()
            self.preview_label.setText("No playback recorded")
            return
        try:
            image_recording = self.app_manager.load_image_recording(image_recording_id)
        except (FileNotFoundError, ValueError) as error:
            self.preview_label.clear()
            self.preview_label.setText(f"No playback: {error}")
            return
        self.player.load(image_recording)
        if self.player.has_frames():
            self.player.play()
        else:
            self.preview_label.clear()

    def apply_filters(self) -> None:
        search = self.search_input.text().strip().lower()
        movement = None
        user = None
        if self.movement_filter.currentIndex() > 0:
            movement = self.movement_filter.currentText()
        if self.user_filter.isEnabled() and self.user_filter.currentIndex() > 0:
            user = self.user_filter.currentText()

        visible_count = 0
        for row in range(self.sample_table.rowCount()):
            match = True
            if movement is not None and self.sample_table.item(row, 0).text() != movement:
                match = False
            if user is not None and self.sample_table.item(row, 1).text() != user:
                match = False
            if match and search:
                row_text = ""
                for column in range(self.sample_table.columnCount()):
                    item = self.sample_table.item(row, column)
                    if item is not None:
                        row_text += item.text().lower() + " "
                if search not in row_text:
                    match = False
            self.sample_table.setRowHidden(row, not match)
            if match:
                visible_count += 1
        selected = self.sample_table.selectedItems()
        if selected and self.sample_table.isRowHidden(selected[0].row()):
            self.sample_table.clearSelection()

        self.count_label.setText(f"{visible_count} of {self.sample_table.rowCount()} recordings")

    def fill_filter(self, combo: QComboBox, all_text: str, column: int) -> None:
        previous = combo.currentText()
        values = set()
        for row in range(self.sample_table.rowCount()):
            item = self.sample_table.item(row, column)
            if item is not None and item.text() != "":
                values.add(item.text())
        combo.blockSignals(True)
        combo.clear()
        combo.addItem(all_text)
        combo.addItems(sorted(values))
        index = combo.findText(previous)
        if index < 0:
            index = 0
        combo.setCurrentIndex(index)
        combo.blockSignals(False)
