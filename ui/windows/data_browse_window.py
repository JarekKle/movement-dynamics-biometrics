import json

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QPushButton, QSizePolicy, QTextEdit


class DataBrowseWindow(QWidget):
    def __init__(self, app_manager):
        super().__init__()
        self.app_manager = app_manager

        layout = QVBoxLayout()

        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)
        content_row = QHBoxLayout()
        list_row = QVBoxLayout()
        movement_browse_row = QHBoxLayout()
        left_panel = QVBoxLayout()
        left_panel.addLayout(list_row)
        left_panel.addLayout(movement_browse_row)

        self.move_desc_row = QTextEdit()
        self.move_desc_row.setReadOnly(True)

        self.move_desc_row.setMinimumWidth(260)
        content_row.setSpacing(20)

        right_panel = QVBoxLayout()
        right_panel.addWidget(self.move_desc_row)

        self.movement_list = QListWidget()
        self.movement_list.itemSelectionChanged.connect(self._on_id_select)
        list_row.addWidget(self.movement_list)
        self.btn_filter = QPushButton("Filter")
        self.btn_filter.clicked.connect(self.filter_movements)
        self.btn_sort = QPushButton("Sort")
        self.btn_sort.clicked.connect(self.sort_results)
        self.btn_menu = QPushButton("Menu")
        self.btn_menu.clicked.connect(self.app_manager.show_menu_window)
        for btn in [
            self.btn_filter,
            self.btn_sort,
            self.btn_menu
        ]:
            movement_browse_row.addWidget(btn)
            btn.setMinimumHeight(48)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        left_panel.addStretch()
        left_panel.setSpacing(10)
        right_panel.addStretch()
        right_panel.setSpacing(10)
        content_row.addLayout(left_panel, stretch=2)
        content_row.addLayout(right_panel, stretch=4)
        layout.addLayout(content_row)
        self.setLayout(layout)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_data()

    def refresh_data(self):
        ids = self.app_manager.get_all_sample_ids()
        self.movement_list.addItems(ids)
    # TODO add filter, sort, proper data display
    def _on_id_select(self):
        selected_id = self.movement_list.selectedItems()[0].text()
        data = self.app_manager.get_sample_data_by_id(selected_id)
        self.move_desc_row.setText(json.dumps(data))
    def filter_movements(self):
        pass

    def sort_results(self):
        pass