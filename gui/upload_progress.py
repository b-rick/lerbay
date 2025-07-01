from collections import deque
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

from config import GoogleConfig
from ebay.EbayImageUploader import EbayImageUploader
from ebay.EbayListingManager import EbayListingManager
from gsheets.GSheetsImageStatusPersister import GSheetsImageStatusPersister
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader
from gsheets.GSheetsListingPersister import GSheetsListingPersister
from gui.upload_worker import UploadWorker


class UploadProgressDialog(QDialog):
    def __init__(
        self,
        item_title: str,
        google_config: GoogleConfig,
        listing_persister: GSheetsListingPersister,
        listing_inputs_reader: GSheetsListingInputReader,
        listing_manager: EbayListingManager,
        picture_uploader: EbayImageUploader,
        picture_persister: GSheetsImageStatusPersister,
        parent=None,
    ):
        super().__init__(parent)
        self.item_title = item_title
        self.worker = None

        self._setup_ui()
        self._create_worker(
            item_title,
            google_config,
            listing_persister,
            listing_inputs_reader,
            listing_manager,
            picture_uploader,
            picture_persister,
        )
        self._connect_signals()
        self._start_upload()

    def _setup_ui(self):
        self.setWindowTitle(f"Uploading: {self.item_title}")
        self.setMinimumWidth(500)
        self.setMinimumHeight(400)

        layout = QVBoxLayout(self)

        self.step_label = QLabel("Starting upload...")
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
        item_title: str,
        google_config: GoogleConfig,
        listing_persister: GSheetsListingPersister,
        listing_inputs_reader: GSheetsListingInputReader,
        listing_manager: EbayListingManager,
        picture_uploader: EbayImageUploader,
        picture_persister: GSheetsImageStatusPersister,
    ):
        self.worker = UploadWorker(
            item_title,
            google_config,
            listing_persister,
            listing_inputs_reader,
            listing_manager,
            picture_uploader,
            picture_persister,
        )

    def _connect_signals(self):
        self.worker.log_message.connect(self._on_log_message)
        self.worker.progress_updated.connect(self._on_progress_updated)
        self.worker.upload_complete.connect(self._on_upload_complete)
        self.worker.upload_failed.connect(self._on_upload_failed)
        self.worker.upload_cancelled.connect(self._on_upload_cancelled)

    def _start_upload(self):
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

    def _on_upload_complete(self, item_url: str):
        self.step_label.setText("Upload complete!")
        self._finish_upload()

    def _on_upload_failed(self, error_message: str):
        self.step_label.setText("Upload failed")
        self._finish_upload()

    def _on_upload_cancelled(self):
        self.step_label.setText("Upload cancelled")
        self._finish_upload()

    def _finish_upload(self):
        self.cancel_button.setEnabled(False)
        self.ok_button.setEnabled(True)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait()
        event.accept()


class ItemStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ErrorDetailsDialog(QDialog):
    def __init__(self, item_title: str, error_message: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Error Details: {item_title}")
        self.setMinimumWidth(500)
        self.setMinimumHeight(300)

        layout = QVBoxLayout(self)

        header = QLabel(f"Upload failed for: {item_title}")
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
    def __init__(self, item_title: str, parent=None):
        super().__init__(parent)
        self.item_title = item_title
        self.status = ItemStatus.PENDING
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

        self.title_label = QLabel(self.item_title)
        self.title_label.setMinimumWidth(200)
        layout.addWidget(self.title_label, stretch=1)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedWidth(150)
        layout.addWidget(self.progress_bar)

        self.status_text = QLabel("Pending")
        self.status_text.setFixedWidth(100)
        layout.addWidget(self.status_text)

        self.show_error_button = QPushButton("Show Error")
        self.show_error_button.setFixedWidth(80)
        self.show_error_button.setVisible(False)
        self.show_error_button.clicked.connect(self._on_show_error_clicked)
        layout.addWidget(self.show_error_button)

    def set_status(self, status: ItemStatus, message: str = ""):
        self.status = status
        status_indicators = {
            ItemStatus.PENDING: ("[ ]", "Pending"),
            ItemStatus.IN_PROGRESS: ("[>]", "Uploading..."),
            ItemStatus.COMPLETED: ("[+]", "Complete"),
            ItemStatus.FAILED: ("[X]", "Failed"),
            ItemStatus.CANCELLED: ("[-]", "Cancelled"),
        }
        indicator, default_msg = status_indicators.get(status, ("[ ]", "Unknown"))
        self.status_label.setText(indicator)
        self.status_text.setText(default_msg)

        if status == ItemStatus.FAILED:
            self.error_message = message
            self.show_error_button.setVisible(bool(message))
        else:
            self.show_error_button.setVisible(False)

        if status == ItemStatus.COMPLETED:
            self.setStyleSheet("background-color: #d4edda;")
        elif status == ItemStatus.FAILED:
            self.setStyleSheet("background-color: #f8d7da;")
        elif status == ItemStatus.IN_PROGRESS:
            self.setStyleSheet("background-color: #fff3cd;")
        elif status == ItemStatus.CANCELLED:
            self.setStyleSheet("background-color: #e2e3e5;")
        else:
            self.setStyleSheet("")

    def set_progress(self, progress: int):
        self.progress_bar.setValue(progress)

    def _on_show_error_clicked(self):
        if self.error_message:
            dialog = ErrorDetailsDialog(self.item_title, self.error_message, self)
            dialog.exec()


class MultiUploadProgressDialog(QDialog):
    def __init__(
        self,
        item_titles: list[str],
        max_concurrent: int,
        google_config: GoogleConfig,
        listing_persister: GSheetsListingPersister,
        listing_inputs_reader: GSheetsListingInputReader,
        listing_manager: EbayListingManager,
        picture_uploader: EbayImageUploader,
        picture_persister: GSheetsImageStatusPersister,
        parent=None,
    ):
        super().__init__(parent)
        self.item_titles = item_titles
        self.max_concurrent = max_concurrent

        # State tracking
        self.pending_queue: deque[str] = deque(item_titles)
        self.active_workers: dict[str, UploadWorker] = {}
        self.item_widgets: dict[str, ItemProgressWidget] = {}
        self.success_count = 0
        self.fail_count = 0

        self._google_config = google_config
        self._listing_persister = listing_persister
        self._listing_inputs_reader = listing_inputs_reader
        self._listing_manager = listing_manager
        self._picture_uploader = picture_uploader
        self._picture_persister = picture_persister

        self._setup_ui()
        self._start_uploads()

    def _setup_ui(self):
        item_count = len(self.item_titles)
        self.setWindowTitle(f"Uploading {item_count} item(s)")
        self.setMinimumWidth(700)
        self.setMinimumHeight(500)

        layout = QVBoxLayout(self)

        self.overall_label = QLabel(f"Uploading 0/{item_count} items...")
        layout.addWidget(self.overall_label)

        self.overall_progress = QProgressBar()
        self.overall_progress.setRange(0, item_count)
        self.overall_progress.setValue(0)
        layout.addWidget(self.overall_progress)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        self.items_layout = QVBoxLayout(scroll_content)
        self.items_layout.setSpacing(4)

        for title in self.item_titles:
            widget = ItemProgressWidget(title)
            self.item_widgets[title] = widget
            self.items_layout.addWidget(widget)

        self.items_layout.addStretch()
        scroll_area.setWidget(scroll_content)
        layout.addWidget(scroll_area, stretch=1)

        log_label = QLabel("Log:")
        layout.addWidget(log_label)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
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

    def _start_uploads(self):
        while len(self.active_workers) < self.max_concurrent and self.pending_queue:
            item_title = self.pending_queue.popleft()
            self._start_single_upload(item_title)

    def _start_single_upload(self, item_title: str):
        worker = UploadWorker(
            item_title,
            self._google_config,
            self._listing_persister,
            self._listing_inputs_reader,
            self._listing_manager,
            self._picture_uploader,
            self._picture_persister,
        )

        worker.log_message.connect(
            lambda msg, t=item_title: self._on_log_message(t, msg)
        )
        worker.progress_updated.connect(lambda p, t=item_title: self._on_progress(t, p))
        worker.upload_complete.connect(
            lambda url, t=item_title: self._on_complete(t, url)
        )
        worker.upload_failed.connect(lambda err, t=item_title: self._on_failed(t, err))
        worker.upload_cancelled.connect(lambda t=item_title: self._on_cancelled(t))

        self.active_workers[item_title] = worker
        self.item_widgets[item_title].set_status(ItemStatus.IN_PROGRESS)
        worker.start()

    def _on_log_message(self, item_title: str, message: str):
        self.log_text.append(f"[{item_title}] {message}")
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )

    def _on_progress(self, item_title: str, progress: int):
        if item_title in self.item_widgets:
            self.item_widgets[item_title].set_progress(progress)

    def _on_complete(self, item_title: str, item_url: str):
        self.success_count += 1
        if item_title in self.item_widgets:
            self.item_widgets[item_title].set_status(ItemStatus.COMPLETED)
            self.item_widgets[item_title].set_progress(100)
        if item_title in self.active_workers:
            del self.active_workers[item_title]
        self._update_overall_progress()
        self._start_next_if_available()

    def _on_failed(self, item_title: str, error_message: str):
        self.fail_count += 1
        if item_title in self.item_widgets:
            self.item_widgets[item_title].set_status(ItemStatus.FAILED, error_message)
        if item_title in self.active_workers:
            del self.active_workers[item_title]
        self._update_overall_progress()
        self._start_next_if_available()

    def _on_cancelled(self, item_title: str):
        if item_title in self.item_widgets:
            self.item_widgets[item_title].set_status(ItemStatus.CANCELLED)
        if item_title in self.active_workers:
            del self.active_workers[item_title]
        self._update_overall_progress()
        self._start_next_if_available()

    def _update_overall_progress(self):
        completed = self.success_count + self.fail_count
        total = len(self.item_titles)
        self.overall_progress.setValue(completed)
        self.overall_label.setText(f"Processed {completed}/{total} items...")

    def _start_next_if_available(self):
        if self.pending_queue and len(self.active_workers) < self.max_concurrent:
            item_title = self.pending_queue.popleft()
            self._start_single_upload(item_title)
        elif not self.active_workers and not self.pending_queue:
            self._on_all_complete()

    def _on_cancel_clicked(self):
        self.cancel_button.setEnabled(False)
        self.cancel_button.setText("Cancelling...")

        while self.pending_queue:
            title = self.pending_queue.popleft()
            self.item_widgets[title].set_status(ItemStatus.CANCELLED)

        for worker in self.active_workers.values():
            worker.requestInterruption()

    def _on_all_complete(self):
        total = len(self.item_titles)
        self.overall_label.setText(
            f"Complete: {self.success_count} succeeded, {self.fail_count} failed "
            f"out of {total}"
        )
        self._finish_upload()

    def _finish_upload(self):
        self.cancel_button.setEnabled(False)
        self.ok_button.setEnabled(True)

    def closeEvent(self, event):
        """Handle dialog close - cancel all workers."""
        for worker in list(self.active_workers.values()):
            if worker.isRunning():
                worker.requestInterruption()
                worker.wait()
        event.accept()
