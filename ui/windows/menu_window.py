from __future__ import annotations

from datetime import datetime

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices, QShowEvent
from PyQt6.QtWidgets import QGroupBox, QHBoxLayout, QApplication, \
    QSizePolicy, QFormLayout
from PyQt6.QtWidgets import QWidget, QPushButton, QVBoxLayout, QLabel

from application import app_paths
from domain.recording.recording_action import RecordingAction


class MenuWindow(QWidget):
    def __init__(self, app_manager: "AppManager"):
        super().__init__()
        self.app_manager = app_manager

        layout = QVBoxLayout()

        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)

        title_label = QLabel(app_paths.APP_DISPLAY_NAME)
        title_label.setStyleSheet("font-size: 22pt; font-weight: bold;")

        subtitle_label = QLabel("Biometric identification based on movement patterns")
        subtitle_label.setStyleSheet("font-size: 12pt;")
        subtitle_label.setObjectName("statusLabel")
        layout.addWidget(title_label)
        layout.addWidget(subtitle_label)

        content_row = QHBoxLayout()
        content_row.setSpacing(20)

        nav_box = QGroupBox("Navigation")
        nav_row = QVBoxLayout(nav_box)
        nav_row.setSpacing(10)

        self.btn_register = QPushButton("Register movement pattern")
        self.btn_record = QPushButton("Record sample")
        self.btn_classify = QPushButton("Classify")
        self.btn_browse = QPushButton("Browse data")

        self.btn_register.clicked.connect(self.register_movement_pattern)
        self.btn_record.clicked.connect(self.record_new_movement)
        self.btn_classify.clicked.connect(self.app_manager.show_classification_window)
        self.btn_browse.clicked.connect(self.app_manager.show_data_browse_window)
        for btn in [
            self.btn_register,
            self.btn_record,
            self.btn_classify,
            self.btn_browse
        ]:
            btn.setMinimumHeight(48)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            nav_row.addWidget(btn)
        nav_row.addStretch()
        content_row.addWidget(nav_box, stretch=3)

        db_box = QGroupBox("Database")
        db_layout = QVBoxLayout(db_box)
        db_form = QFormLayout()
        self.pattern_count_label = QLabel("0")
        self.samples_count_label = QLabel("0")
        self.users_count_label = QLabel("0")
        self.last_session_date_label = QLabel("-")
        db_form.addRow("Movement patterns:", self.pattern_count_label)
        db_form.addRow("Samples:", self.samples_count_label)
        db_form.addRow("Users:", self.users_count_label)
        db_form.addRow("Last session:", self.last_session_date_label)
        db_layout.addLayout(db_form)
        self.data_folder_label = QLabel()
        self.data_folder_label.setObjectName("statusLabel")
        self.data_folder_label.setWordWrap(True)
        db_layout.addWidget(self.data_folder_label)
        db_layout.addStretch()
        data_folder_btn = QPushButton("Open data folder")
        data_folder_btn.clicked.connect(self.open_data_folder)
        db_layout.addWidget(data_folder_btn)
        content_row.addWidget(db_box, stretch=2)

        layout.addLayout(content_row, stretch=1)

        option_row = QHBoxLayout()
        testing_btn = QPushButton("Sensor test")
        settings_btn = QPushButton("Settings")
        about_btn = QPushButton("About")
        exit_btn = QPushButton("Exit")
        for btn in [
            testing_btn,
            settings_btn,
            about_btn
        ]:
            option_row.addWidget(btn)
        option_row.addStretch()
        option_row.addWidget(exit_btn)

        testing_btn.clicked.connect(self.app_manager.show_movement_testing_window)
        settings_btn.clicked.connect(self.app_manager.show_config_window)
        about_btn.clicked.connect(self.app_manager.show_about_window)
        exit_btn.clicked.connect(self.exit_app)

        layout.addLayout(option_row)
        self.setLayout(layout)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.refresh_database_summary()

    def register_movement_pattern(self) -> None:
        self.app_manager.show_registration_window(RecordingAction.REGISTER)

    def record_new_movement(self) -> None:
        self.app_manager.show_registration_window(RecordingAction.RECREATE)

    @staticmethod
    def open_data_folder() -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(app_paths.data_dir())))

    @staticmethod
    def exit_app() -> None:
        QApplication.instance().quit()

    def refresh_database_summary(self) -> None:
        try:
            summary = self.app_manager.get_dataset_summary()
            error = None
        except (OSError, ValueError) as e:
            summary = {"patterns": 0, "samples": 0, "users": 0, "last_session": None}
            error = str(e)
        self.pattern_count_label.setText(str(summary["patterns"]))
        self.samples_count_label.setText(str(summary["samples"]))
        self.users_count_label.setText(str(summary["users"]))
        if summary["last_session"] is not None:
            self.last_session_date_label.setText(
                datetime.fromtimestamp(summary["last_session"]).strftime("%d.%m.%Y %H:%M"))
        else:
            self.last_session_date_label.setText("-")
        self.data_folder_label.setText(error or str(app_paths.data_dir()))

        has_patterns = summary["patterns"] > 0
        self.btn_record.setEnabled(has_patterns)
        self.btn_record.setToolTip("" if has_patterns else "Register a movement pattern first")
        has_samples = summary["samples"] > 0
        self.btn_classify.setEnabled(has_samples)
        self.btn_classify.setToolTip("" if has_samples else "Record samples first")
