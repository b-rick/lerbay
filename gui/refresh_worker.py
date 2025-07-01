
from PySide6.QtCore import QThread, Signal

from ebay.EbayListingManager import EbayListingManager
from gsheets.GSheetsListingPersister import GSheetsListingPersister, Listing


class RefreshWorker(QThread):
    log_message = Signal(str)
    progress_updated = Signal(int)
    refresh_complete = Signal()
    refresh_failed = Signal(str)
    refresh_cancelled = Signal()

    def __init__(
        self,
        listing_persister: GSheetsListingPersister,
        listing_manager: EbayListingManager,
    ):
        super().__init__()
        self.listing_persister = listing_persister
        self.listing_manager = listing_manager

    def _check_cancelled(self) -> bool:
        if self.isInterruptionRequested():
            self.log_message.emit("Cancelled by user.")
            self.refresh_cancelled.emit()
            return True
        return False

    def _get_listings(self) -> list[Listing]:
        self.progress_updated.emit(0)
        self.log_message.emit("Getting live listings from google sheets...")
        persisted_listings = self.listing_persister.get_listings()
        self.progress_updated.emit(5)
        return persisted_listings

    def _refresh_status(self, persisted_listings: list[Listing]):
        total_listings = len(persisted_listings)
        for i, persisted_listing in enumerate(persisted_listings):
            if self._check_cancelled():
                return

            item_id = persisted_listing.item_id
            title = persisted_listing.title
            self.log_message.emit(f"Refreshing listing status of {title} [{item_id}]")
            listing = self.listing_manager.get_listing_status(item_id)

            if listing is None:
                self.log_message.emit(
                    f"Listing {title} [{item_id}] not found. Removing from gsheets..."
                )
                self.listing_persister.remove(item_id)
            else:
                self.log_message.emit(f"Updating listing {title} [{item_id}]")
                self.listing_persister.update(listing)

            progress = 5 + int(((i + 1) / total_listings) * 100)
            self.progress_updated.emit(progress)
        self.progress_updated.emit(100)

    def run(self):
        try:
            self._run_refresh()
        except Exception as e:
            self.log_message.emit(f"Error: {e}")
            self.refresh_failed.emit(str(e))

    def _run_refresh(self):
        if self._check_cancelled():
            return

        listings = self._get_listings()
        if listings is None:
            return

        if self._check_cancelled():
            return

        self._refresh_status(listings)
        self.log_message.emit("Successfully refreshed all listings")
        self.refresh_complete.emit()
