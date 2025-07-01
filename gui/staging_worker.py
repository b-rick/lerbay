from PySide6.QtCore import QThread, Signal

from config import GoogleConfig
from controller import stage_folders
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader


class StagingWorker(QThread):
    log_message = Signal(str)
    progress_updated = Signal(int)
    staging_complete = Signal(int, int)  # (staged_count, skipped_count)
    staging_failed = Signal(str)
    staging_cancelled = Signal()

    def __init__(
        self,
        folder_names: list[str],
        google_config: GoogleConfig,
        listing_inputs_reader: GSheetsListingInputReader,
    ):
        super().__init__()
        self.folder_names = folder_names
        self.google_config = google_config
        self.listing_inputs_reader = listing_inputs_reader

    def _check_cancelled(self) -> bool:
        if self.isInterruptionRequested():
            self.log_message.emit("Cancelled by user.")
            self.staging_cancelled.emit()
            return True
        return False

    def run(self):
        try:
            self._run_staging()
        except Exception as e:
            self.log_message.emit(f"Error: {e}")
            self.staging_failed.emit(str(e))

    def _run_staging(self):
        if self._check_cancelled():
            return

        total = len(self.folder_names)
        self.log_message.emit(f"Staging {total} folder(s)...")
        self.progress_updated.emit(10)

        if self._check_cancelled():
            return

        self.log_message.emit("Checking existing folders in Google Sheets...")
        self.progress_updated.emit(30)

        if self._check_cancelled():
            return

        self.log_message.emit("Staging folders...")
        staged_count = stage_folders(
            self.folder_names,
            self.google_config,
            self.listing_inputs_reader,
        )
        self.progress_updated.emit(90)

        skipped_count = total - staged_count

        if staged_count > 0:
            self.log_message.emit(f"Successfully staged {staged_count} folder(s)")
        if skipped_count > 0:
            self.log_message.emit(f"Skipped {skipped_count} folder(s) (already staged or not found)")

        self.progress_updated.emit(100)
        self.log_message.emit("Staging complete!")
        self.staging_complete.emit(staged_count, skipped_count)
