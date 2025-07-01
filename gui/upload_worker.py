import os

from PySide6.QtCore import QThread, Signal

from config import GoogleConfig
from ebay.EbayImageUploader import EbayImageUploader
from ebay.EbayListingManager import EbayListingManager
from gsheets.GSheetsImageStatusPersister import (
    GSheetsImageStatusPersister,
    PictureUploadResult,
    UploadStatus,
)
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader, InventoryItem
from gsheets.GSheetsListingPersister import GSheetsListingPersister


def _is_image_file(file: str) -> bool:
    return (
        file.lower().endswith(".png")
        or file.lower().endswith(".jpg")
        or file.lower().endswith(".jpeg")
    )


def _gdrive_path(gdrive_mount: str, path: str) -> str:
    return f"{gdrive_mount}{path}"


class UploadWorker(QThread):
    log_message = Signal(str)
    progress_updated = Signal(int)
    upload_complete = Signal(str)
    upload_failed = Signal(str)
    upload_cancelled = Signal()

    def __init__(
        self,
        item_title: str,
        google_config: GoogleConfig,
        listing_persister: GSheetsListingPersister,
        listing_inputs_reader: GSheetsListingInputReader,
        listing_manager: EbayListingManager,
        picture_uploader: EbayImageUploader,
        picture_persister: GSheetsImageStatusPersister,
    ):
        super().__init__()
        self.item_title = item_title
        self.google_config = google_config
        self.listing_persister = listing_persister
        self.listing_inputs_reader = listing_inputs_reader
        self.listing_manager = listing_manager
        self.picture_uploader = picture_uploader
        self.picture_persister = picture_persister

    def _check_cancelled(self) -> bool:
        if self.isInterruptionRequested():
            self.log_message.emit("Cancelled by user.")
            self.upload_cancelled.emit()
            return True
        return False

    def _fail(self, error_msg: str):
        self.log_message.emit(f"Error: {error_msg}")
        self.upload_failed.emit(error_msg)

    def _check_not_already_listed(self) -> bool:
        self.log_message.emit(f'Checking if "{self.item_title}" already listed...')
        self.progress_updated.emit(0)

        listing = self.listing_persister.get_listing_by_title(self.item_title)
        if listing is not None:
            self._fail(
                f"Listing for item {listing.title} ({listing.item_id}) has already "
                f"been listed and is in status: {listing.listing_status}"
            )
            return False

        self.log_message.emit(f'Checking if "{self.item_title}" already listed...done')
        self.progress_updated.emit(5)
        return True

    def _get_inventory_item(self) -> InventoryItem | None:
        self.log_message.emit(f'Retrieving listing "{self.item_title}"...')

        inv_item = self.listing_inputs_reader.get_listing_input_by_title(
            self.item_title
        )
        if inv_item is None:
            self._fail(f"Could not find inventory item with title: {self.item_title}")
            return None

        self.log_message.emit(f'Retrieving listing "{self.item_title}"...done')
        self.progress_updated.emit(10)
        return inv_item

    def _get_image_files(self, inv_item: InventoryItem) -> list[str] | None:
        self.log_message.emit("Retrieving photo manifest...")

        image_folder_path = _gdrive_path(
            self.google_config.drive_mount, inv_item.image_folder
        )

        if not os.path.isdir(image_folder_path):
            self._fail(f"Folder {image_folder_path} does not exist!")
            return None

        image_files = [f for f in os.listdir(image_folder_path) if _is_image_file(f)]
        self.log_message.emit(
            f"Retrieving photo manifest...found {len(image_files)} images"
        )
        self.progress_updated.emit(15)
        return image_files

    def _upload_images(
        self, image_folder_path: str, image_files: list[str]
    ) -> list[PictureUploadResult] | None:
        total_images = len(image_files)
        upload_results: list[PictureUploadResult] = []

        for i, image_file in enumerate(image_files):
            if self._check_cancelled():
                return None

            existing_result = self.picture_persister.get_upload_result(
                image_folder_path, image_file
            )
            if (
                existing_result is not None
                and existing_result.status == UploadStatus.SUCCESS
            ):
                self.log_message.emit(f"Skipping {image_file} (already uploaded)")
                continue

            self.log_message.emit(f"Uploading photo {image_file}...")

            if total_images > 0:
                progress = 15 + int(((i + 1) / total_images) * 55)
            else:
                progress = 70

            try:
                result = self.picture_uploader.upload(image_folder_path, image_file)
                upload_results.append(result)
                self.log_message.emit(f"Uploading photo {image_file}...done")
            except Exception as e:
                self.log_message.emit(f"Error uploading {image_file}: {e}")
                upload_results.append(
                    PictureUploadResult(
                        UploadStatus.ERROR,
                        image_file.split(".")[0],
                        image_folder_path,
                        "",
                        "",
                        "",
                        "",
                    )
                )

            self.progress_updated.emit(progress)

        self.progress_updated.emit(70)
        return upload_results

    def _persist_image_results(self, upload_results: list[PictureUploadResult]):
        self.log_message.emit("Saving image upload results...")

        for upload_result in upload_results:
            self.picture_persister.persist(upload_result)

        self.log_message.emit("Saving image upload results...done")
        self.progress_updated.emit(75)

    def _get_persisted_images(
        self, inv_item: InventoryItem
    ) -> list[PictureUploadResult]:
        self.log_message.emit("Retrieving photo upload results...")

        images = self.picture_persister.get_upload_results(
            _gdrive_path(self.google_config.drive_mount, inv_item.image_folder)
        )

        self.log_message.emit("Retrieving photo upload results...done")
        self.progress_updated.emit(80)
        return images

    def _create_listing(
        self, inv_item: InventoryItem, images: list[PictureUploadResult]
    ) -> str | None:
        self.log_message.emit("Creating eBay listing...")

        main_content = inv_item.main_content()
        item_specifics = inv_item.item_specifics()
        result = self.listing_manager.post_listing(main_content, item_specifics, images)

        if not result.success:
            error_messages = result.get_error_messages()
            if error_messages:
                error_detail = "\n".join(error_messages)
                self._fail(error_detail)
            else:
                self._fail("Listing failed to upload - unknown error")
            return None

        successful_listing = self.listing_manager.get_listing_status(result.item_id)
        if successful_listing is None:
            self._fail("Listing failed to upload - could not get listing status")
            return None

        self.log_message.emit("Creating eBay listing...done")
        self.progress_updated.emit(95)

        self.log_message.emit("Saving listing result...")
        self.listing_persister.persist(successful_listing)
        self.log_message.emit("Saving listing result...done")
        self.progress_updated.emit(100)

        return successful_listing.item_url

    def run(self):
        try:
            self._run_upload()
        except Exception as e:
            self.log_message.emit(f"Error: {e}")
            self.upload_failed.emit(str(e))

    def _run_upload(self):
        if self._check_cancelled():
            return

        if not self._check_not_already_listed():
            return

        if self._check_cancelled():
            return

        inv_item = self._get_inventory_item()
        if inv_item is None:
            return

        if self._check_cancelled():
            return

        image_files = self._get_image_files(inv_item)
        if image_files is None:
            return

        if self._check_cancelled():
            return

        image_folder_path = _gdrive_path(
            self.google_config.drive_mount, inv_item.image_folder
        )
        upload_results = self._upload_images(image_folder_path, image_files)
        if upload_results is None:
            return

        if self._check_cancelled():
            return

        self._persist_image_results(upload_results)

        if self._check_cancelled():
            return

        inv_item = self._get_inventory_item()
        if inv_item is None:
            return

        images = self._get_persisted_images(inv_item)

        if self._check_cancelled():
            return

        item_url = self._create_listing(inv_item, images)
        if item_url is None:
            return

        self.log_message.emit(f"Successfully created listing: {item_url}")
        self.upload_complete.emit(item_url)
