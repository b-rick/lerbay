from enum import Enum

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ai.GeminiImageClassifier import GeminiImageClassifier
from config import GoogleConfig
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader
from gui.ai_description_worker import AIDescriptionWorker


class ItemGenerationStatus(Enum):
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


class ErrorDetailsDialog(QDialog):
    def __init__(self, image_folder: str, error_message: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Error Details: {image_folder}")
        self.setMinimumWidth(500)
        self.setMinimumHeight(300)

        layout = QVBoxLayout(self)

        header = QLabel(f"Generation failed for: {image_folder}")
        header.setStyleSheet("font-weight: bold;")
        layout.addWidget(header)

        error_text = QTextEdit()
        error_text.setReadOnly(True)
        error_text.setPlainText(error_message)
        layout.addWidget(error_text)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        ok_button = QPushButton("OK")
        ok_button.clicked.connect(self.accept)
        button_layout.addWidget(ok_button)
        layout.addLayout(button_layout)


class ItemProgressWidget(QFrame):
    def __init__(self, image_folder: str, parent=None):
        super().__init__(parent)
        self.image_folder = image_folder
        self.status = ItemGenerationStatus.PENDING
        self.error_message: str | None = None
        self._setup_ui()

    def _setup_ui(self):
        self.setFrameShape(QFrame.Shape.Box)
        self.setFrameShadow(QFrame.Shadow.Raised)
        self.setLineWidth(1)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)

        self.status_label = QLabel("[ ]")
        self.status_label.setFixedWidth(30)
        layout.addWidget(self.status_label)

        self.folder_label = QLabel(self.image_folder)
        self.folder_label.setMinimumWidth(200)
        layout.addWidget(self.folder_label, stretch=1)

        self.status_text = QLabel("Pending")
        self.status_text.setFixedWidth(100)
        layout.addWidget(self.status_text)

        self.show_error_button = QPushButton("Show Error")
        self.show_error_button.setFixedWidth(80)
        self.show_error_button.setVisible(False)
        self.show_error_button.clicked.connect(self._on_show_error_clicked)
        layout.addWidget(self.show_error_button)

    def set_status(self, status: ItemGenerationStatus, message: str = ""):
        self.status = status
        indicators = {
            ItemGenerationStatus.PENDING: ("[ ]", "Pending"),
            ItemGenerationStatus.GENERATING: ("[>]", "Generating..."),
            ItemGenerationStatus.COMPLETED: ("[+]", "Complete"),
            ItemGenerationStatus.FAILED: ("[X]", "Failed"),
        }
        indicator, text = indicators.get(status, ("[ ]", "Unknown"))
        self.status_label.setText(indicator)
        self.status_text.setText(text)

        if status == ItemGenerationStatus.FAILED:
            self.error_message = message
            self.show_error_button.setVisible(bool(message))
        else:
            self.show_error_button.setVisible(False)

        if status == ItemGenerationStatus.COMPLETED:
            self.setStyleSheet("background-color: #d4edda;")
        elif status == ItemGenerationStatus.FAILED:
            self.setStyleSheet("background-color: #f8d7da;")
        elif status == ItemGenerationStatus.GENERATING:
            self.setStyleSheet("background-color: #fff3cd;")
        else:
            self.setStyleSheet("")

    def _on_show_error_clicked(self):
        if self.error_message:
            dialog = ErrorDetailsDialog(self.image_folder, self.error_message, self)
            dialog.exec()


class AIDescriptionProgressDialog(QDialog):
    def __init__(
        self,
        image_folders: list[str],
        batch_size: int,
        google_config: GoogleConfig,
        listing_inputs_reader: GSheetsListingInputReader,
        ai_classifier: GeminiImageClassifier,
        parent=None,
    ):
        super().__init__(parent)
        self.image_folders = image_folders
        self.batch_size = batch_size
        self.google_config = google_config
        self.listing_inputs_reader = listing_inputs_reader
        self.ai_classifier = ai_classifier

        self.item_widgets: dict[str, ItemProgressWidget] = {}
        self.worker: AIDescriptionWorker | None = None

        self._setup_ui()
        self._start_generation()

    def _setup_ui(self):
        total = len(self.image_folders)
        num_batches = (total + self.batch_size - 1) // self.batch_size

        self.setWindowTitle(
            f"Generating AI Descriptions ({total} items, {num_batches} batches)"
        )
        self.setMinimumWidth(700)
        self.setMinimumHeight(500)

        layout = QVBoxLayout(self)

        self.phase_label = QLabel("Phase: AI Generation")
        self.phase_label.setStyleSheet("font-weight: bold;")
        layout.addWidget(self.phase_label)

        self.overall_label = QLabel(f"Processing 0/{total} items...")
        layout.addWidget(self.overall_label)

        self.overall_progress = QProgressBar()
        self.overall_progress.setRange(0, 100)
        self.overall_progress.setValue(0)
        layout.addWidget(self.overall_progress)

        self.batch_label = QLabel(f"Batch 0/{num_batches}")
        layout.addWidget(self.batch_label)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        scroll_content = QWidget()
        self.items_layout = QVBoxLayout(scroll_content)
        self.items_layout.setSpacing(4)

        for folder in self.image_folders:
            widget = ItemProgressWidget(folder)
            self.item_widgets[folder] = widget
            self.items_layout.addWidget(widget)

        self.items_layout.addStretch()
        scroll_area.setWidget(scroll_content)
        layout.addWidget(scroll_area, stretch=1)

        log_label = QLabel("Log:")
        layout.addWidget(log_label)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(120)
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

    def _start_generation(self):
        self.worker = AIDescriptionWorker(
            self.image_folders,
            self.batch_size,
            self.google_config,
            self.listing_inputs_reader,
            self.ai_classifier,
        )

        self.worker.log_message.connect(self._on_log_message)
        self.worker.item_started.connect(self._on_item_started)
        self.worker.item_completed.connect(self._on_item_completed)
        self.worker.batch_started.connect(self._on_batch_started)
        self.worker.batch_completed.connect(self._on_batch_completed)
        self.worker.persist_started.connect(self._on_persist_started)
        self.worker.persist_completed.connect(self._on_persist_completed)
        self.worker.progress_updated.connect(self._on_progress_updated)
        self.worker.generation_complete.connect(self._on_generation_complete)
        self.worker.generation_failed.connect(self._on_generation_failed)
        self.worker.generation_cancelled.connect(self._on_generation_cancelled)

        self.worker.start()

    def _on_log_message(self, message: str):
        self.log_text.append(message)
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )

    def _on_item_started(self, image_folder: str):
        if image_folder in self.item_widgets:
            self.item_widgets[image_folder].set_status(ItemGenerationStatus.GENERATING)

    def _on_item_completed(self, image_folder: str, success: bool, error_msg: str):
        if image_folder in self.item_widgets:
            status = (
                ItemGenerationStatus.COMPLETED
                if success
                else ItemGenerationStatus.FAILED
            )
            self.item_widgets[image_folder].set_status(status, error_msg)

    def _on_batch_started(self, batch_num: int, total_batches: int):
        self.batch_label.setText(f"Batch {batch_num}/{total_batches}")

    def _on_batch_completed(self, batch_num: int, success_count: int, fail_count: int):
        pass

    def _on_persist_started(self, count: int):
        self.phase_label.setText(f"Phase: Persisting {count} items to Google Sheets")

    def _on_persist_completed(self, count: int):
        self.phase_label.setText("Phase: AI Generation")

    def _on_progress_updated(self, progress: int):
        self.overall_progress.setValue(progress)
        total = len(self.image_folders)
        processed = int((progress / 100) * total)
        self.overall_label.setText(f"Processing {processed}/{total} items...")

    def _on_generation_complete(self, success_count: int, fail_count: int):
        self.overall_label.setText(
            f"Complete: {success_count} succeeded, {fail_count} failed"
        )
        self.phase_label.setText("Phase: Complete")
        self._finish_generation()

    def _on_generation_failed(self, error_message: str):
        self.overall_label.setText(f"Failed: {error_message}")
        self.phase_label.setText("Phase: Failed")
        self._finish_generation()

    def _on_generation_cancelled(self):
        self.overall_label.setText("Cancelled by user")
        self.phase_label.setText("Phase: Cancelled")
        self._finish_generation()

    def _on_cancel_clicked(self):
        if self.worker:
            self.worker.requestInterruption()
        self.cancel_button.setEnabled(False)
        self.cancel_button.setText("Cancelling...")

    def _finish_generation(self):
        self.cancel_button.setEnabled(False)
        self.ok_button.setEnabled(True)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait()
        event.accept()
