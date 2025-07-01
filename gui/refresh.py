from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from ebay.EbayListingManager import EbayListingManager
from gsheets.GSheetsListingPersister import GSheetsListingPersister
from gui.refresh_worker import RefreshWorker


class RefreshProgressDialog(QDialog):
    def __init__(
        self,
        listing_persister: GSheetsListingPersister,
        listing_manager: EbayListingManager,
        parent=None,
    ):
        super().__init__(parent)
        self._setup_ui()
        self._create_worker(
            listing_persister,
            listing_manager,
        )
        self._connect_signals()
        self._start_upload()

    def _setup_ui(self):
        self.setWindowTitle("Refreshing")
        self.setMinimumWidth(500)
        self.setMinimumHeight(400)

        layout = QVBoxLayout(self)

        self.step_label = QLabel("Starting refresh...")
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
        listing_persister: GSheetsListingPersister,
        listing_manager: EbayListingManager,
    ):
        self.worker = RefreshWorker(
            listing_persister,
            listing_manager,
        )

    def _connect_signals(self):
        self.worker.log_message.connect(self._on_log_message)
        self.worker.progress_updated.connect(self._on_progress_updated)
        self.worker.refresh_complete.connect(self._on_refresh_complete)
        self.worker.refresh_failed.connect(self._on_refresh_failed)
        self.worker.refresh_cancelled.connect(self._on_refresh_canelled)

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

    def _on_refresh_complete(self):
        self.step_label.setText("Refresh complete!")
        self._finish_refresh()

    def _on_refresh_failed(self, error_message: str):
        self.step_label.setText("Refresh failed")
        self._finish_refresh()

    def _on_refresh_canelled(self):
        self.step_label.setText("Refresh cancelled")
        self._finish_refresh()

    def _finish_refresh(self):
        self.ok_button.setEnabled(True)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.requestInterruption()
            self.worker.wait()
        event.accept()
