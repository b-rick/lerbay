from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
)

from config import GoogleConfig
from controller import available_folders
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader, InventoryItem
from gui.staging_worker import StagingWorker


class StagingProgressDialog(QDialog):
    def __init__(
        self,
        folder_names: list[str],
        google_config: GoogleConfig,
        listing_inputs_reader: GSheetsListingInputReader,
        parent=None,
    ):
        super().__init__(parent)
        self.folder_names = folder_names
        self.staged_count = 0
        self.skipped_count = 0

        self._setup_ui()
        self._create_worker(folder_names, google_config, listing_inputs_reader)
        self._connect_signals()
        self._start_staging()

    def _setup_ui(self):
        self.setWindowTitle(f"Staging {len(self.folder_names)} folder(s)")
        self.setMinimumWidth(500)
        self.setMinimumHeight(400)

        layout = QVBoxLayout(self)

        self.step_label = QLabel("Starting staging...")
        layout.addWidget(self.step_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        log_label = QLabel("Log:")
        layout.addWidget(log_label)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        layout.addWidget(self.log_text)

        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self._on_cancel_clicked)
        button_layout.addWidget(self.cancel_button)

        self.ok_button = QPushButton("OK")
        self.ok_button.setEnabled(False)
        self.ok_button.clicked.connect(self.accept)
        button_layout.addWidget(self.ok_button)

        layout.addLayout(button_layout)

    def _create_worker(
        self,
        folder_names: list[str],
        google_config: GoogleConfig,
        listing_inputs_reader: GSheetsListingInputReader,
    ):
        self.worker = StagingWorker(
            folder_names,
            google_config,
            listing_inputs_reader,
        )

    def _connect_signals(self):
        self.worker.log_message.connect(self._on_log_message)
        self.worker.progress_updated.connect(self._on_progress_updated)
        self.worker.staging_complete.connect(self._on_staging_complete)
        self.worker.staging_failed.connect(self._on_staging_failed)
        self.worker.staging_cancelled.connect(self._on_staging_cancelled)

    def _start_staging(self):
        self.worker.start()

    def _on_cancel_clicked(self):
        self.worker.requestInterruption()
        self.cancel_button.setEnabled(False)
        self.cancel_button.setText("Cancelling...")

    def _on_log_message(self, message: str):
        self.log_text.append(message)
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )

    def _on_progress_updated(self, progress: int):
        self.progress_bar.setValue(progress)

    def _on_staging_complete(self, staged_count: int, skipped_count: int):
        self.staged_count = staged_count
        self.skipped_count = skipped_count
        self.step_label.setText(
            f"Staging complete! {staged_count} staged, {skipped_count} skipped."
        )
        self._finish_staging()

    def _on_staging_failed(self, error_message: str):
        self.step_label.setText("Staging failed")
        self._finish_staging()

    def _on_staging_cancelled(self):
        self.step_label.setText("Staging cancelled")
        self._finish_staging()

    def _finish_staging(self):
        self.cancel_button.setEnabled(False)
        self.ok_button.setEnabled(True)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait()
        event.accept()


class FolderStagingDialog(QDialog):
    def __init__(
        self,
        google_config: GoogleConfig,
        listing_inputs_reader: GSheetsListingInputReader,
        parent=None,
    ):
        super().__init__(parent)
        self.google_config = google_config
        self.listing_inputs_reader = listing_inputs_reader

        self._setup_ui()
        self._load_unstaged_folders()

    def _setup_ui(self):
        self.setWindowTitle("Stage Folders")
        self.setMinimumWidth(500)
        self.setMinimumHeight(400)

        layout = QVBoxLayout(self)

        # Selection buttons row
        selection_layout = QHBoxLayout()

        self.select_all_button = QPushButton("Select All")
        self.select_all_button.clicked.connect(self._on_select_all)
        selection_layout.addWidget(self.select_all_button)

        self.clear_selection_button = QPushButton("Clear Selection")
        self.clear_selection_button.clicked.connect(self._on_clear_selection)
        selection_layout.addWidget(self.clear_selection_button)

        selection_layout.addStretch()
        layout.addLayout(selection_layout)

        # Table with checkbox column
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["", "Folder Name"])
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemChanged.connect(self._on_item_changed)
        self.table.doubleClicked.connect(self._on_row_double_clicked)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.resizeSection(0, 30)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        layout.addWidget(self.table)

        # Bottom buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)

        self.stage_button = QPushButton("Stage")
        self.stage_button.setEnabled(False)
        self.stage_button.clicked.connect(self._on_stage_clicked)
        button_layout.addWidget(self.stage_button)

        layout.addLayout(button_layout)

    def _load_unstaged_folders(self):
        # Get all folders from GDrive
        all_folders = available_folders(self.google_config)

        # Get folders already in Google Sheets
        inputs_df = self.listing_inputs_reader.get_listing_inputs_df()
        if inputs_df.empty:
            staged_folders = set()
        else:
            staged_folders = set(inputs_df["image_folder"].dropna().values)

        # Filter to only unstaged folders
        unstaged_folders = [f for f in all_folders if f not in staged_folders]

        self.table.blockSignals(True)
        self.table.setRowCount(len(unstaged_folders))

        for row_idx, folder_name in enumerate(sorted(unstaged_folders)):
            checkbox_item = QTableWidgetItem()
            checkbox_item.setFlags(
                Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled
            )
            checkbox_item.setCheckState(Qt.CheckState.Unchecked)

            folder_item = QTableWidgetItem(folder_name)

            self.table.setItem(row_idx, 0, checkbox_item)
            self.table.setItem(row_idx, 1, folder_item)

        self.table.blockSignals(False)
        self._update_stage_button()

    def _on_item_changed(self, item: QTableWidgetItem):
        if item.column() == 0:
            self._update_stage_button()

    def _on_row_double_clicked(self, index):
        row = index.row()
        checkbox_item = self.table.item(row, 0)
        if checkbox_item:
            if checkbox_item.checkState() == Qt.CheckState.Checked:
                checkbox_item.setCheckState(Qt.CheckState.Unchecked)
            else:
                checkbox_item.setCheckState(Qt.CheckState.Checked)

    def _on_select_all(self):
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item:
                checkbox_item.setCheckState(Qt.CheckState.Checked)
        self.table.blockSignals(False)
        self._update_stage_button()

    def _on_clear_selection(self):
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item:
                checkbox_item.setCheckState(Qt.CheckState.Unchecked)
        self.table.blockSignals(False)
        self._update_stage_button()

    def _get_checked_count(self) -> int:
        count = 0
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.CheckState.Checked:
                count += 1
        return count

    def _update_stage_button(self):
        count = self._get_checked_count()
        self.stage_button.setEnabled(count > 0)
        if count > 1:
            self.stage_button.setText(f"Stage ({count} folders)")
        else:
            self.stage_button.setText("Stage")

    def _get_selected_folders(self) -> list[str]:
        folders = []
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.CheckState.Checked:
                folder_item = self.table.item(row, 1)
                if folder_item:
                    folders.append(folder_item.text())
        return folders

    def _on_stage_clicked(self):
        selected_folders = self._get_selected_folders()
        if not selected_folders:
            return

        dialog = StagingProgressDialog(
            selected_folders,
            self.google_config,
            self.listing_inputs_reader,
            parent=self,
        )
        dialog.exec()
        self._load_unstaged_folders()
