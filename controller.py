import logging
import os

from config import GoogleConfig
from ebay.EbayImageUploader import EbayImageUploader
from ebay.EbayListingManager import EbayListingManager
from gsheets.GSheetsImageStatusPersister import (
    GSheetsImageStatusPersister,
    PictureUploadResult,
    UploadStatus,
)
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader, InventoryItem
from gsheets.GSheetsListingPersister import GSheetsListingPersister, Listing
from utils import gdrive_path, image_files

logger = logging.getLogger(__name__)

def upload_folder(
    uploader: EbayImageUploader,
    persister: GSheetsImageStatusPersister,
    image_folder_path: str,
) -> list[PictureUploadResult | Exception]:
    if not os.path.isdir(image_folder_path):
        raise FileNotFoundError(f"Folder {image_folder_path} does not exist!")
    png_files = image_files(image_folder_path)

    results = []
    for png_file in png_files:
        my_upload_result = persister.get_upload_result(image_folder_path, png_file)
        if (
            my_upload_result is not None
            and my_upload_result.status == UploadStatus.SUCCESS
        ):
            continue
        try:
            logger.info(f"Uploading {image_folder_path}/{png_file}")
            results.append(uploader.upload(image_folder_path, png_file))
        except Exception as e:
            logger.error(f"Error detected while uploading image: {e}")
            results.append(
                PictureUploadResult(
                    UploadStatus.ERROR, png_file, image_folder_path, "", "", "", ""
                )
            )
    return results


def make_listing(
    listing_manager: EbayListingManager,
    images: list[PictureUploadResult],
    item: InventoryItem,
) -> Listing | None:
    main_content = item.main_content()
    item_specifics = item.item_specifics()
    result = listing_manager.post_listing(main_content, item_specifics, images)
    if not result.success:
        return None
    return listing_manager.get_listing_status(result.item_id)


def upload(
    item_name: str,
    google_config: GoogleConfig,
    listing_persister: GSheetsListingPersister,
    listing_inputs_reader: GSheetsListingInputReader,
    listing_manager: EbayListingManager,
    picture_uploader: EbayImageUploader,
    picture_persister: GSheetsImageStatusPersister,
):
    listing = listing_persister.get_listing_by_title(item_name)
    if listing is not None:
        raise SystemExit(
            f"Listing for item {listing.title} ({listing.item_id}) has already "
            + f"been listed and is in status: {listing.listing_status}"
        )

    inv_item = listing_inputs_reader.get_listing_input_by_title(item_name)

    upload_results = upload_folder(
        picture_uploader,
        picture_persister,
        gdrive_path(google_config.drive_mount, inv_item.image_folder),
    )

    for upload_result in upload_results:
        picture_persister.persist(upload_result)

    inv_item = listing_inputs_reader.get_listing_input_by_title(item_name)
    images = picture_persister.get_upload_results(
        gdrive_path(google_config.drive_mount, inv_item.image_folder)
    )

    successful_listing = make_listing(listing_manager, images, inv_item)
    if successful_listing is None:
        logger.error("Listing failed to upload... something went wrong")
        return

    listing_persister.persist(successful_listing)

    logger.info("Successfully listed ebay item!")
    logger.info(f"Inventory item: {inv_item}")
    logger.info(f"Listing: {successful_listing}")


def refresh(
    listing_persister: GSheetsListingPersister,
    listing_manager: EbayListingManager,
):
    persisted_listings = listing_persister.get_listings()
    for persisted_listing in persisted_listings:
        item_id = persisted_listing.item_id
        listing = listing_manager.get_listing_status(item_id)
        if listing is None:
            listing_persister.remove(item_id)
        listing_persister.update(listing)


def unlisted_items(
    listing_persister: GSheetsListingPersister,
    listing_inputs_reader: GSheetsListingInputReader,
) -> list[str]:
    listings_df = listing_persister.get_listings_df()
    titles = listings_df["title"]
    inputs_df = listing_inputs_reader.get_listing_inputs_df()
    listings_filter = ~inputs_df["title"].isin(titles)
    return list(inputs_df[listings_filter]["title"])


def stage(
    folder_name: str,
    google_config: GoogleConfig,
    listing_inputs_reader: GSheetsListingInputReader,
) -> bool:
    full_path = gdrive_path(google_config.drive_mount, folder_name)
    if not os.path.isdir(full_path):
        raise FileNotFoundError(f"Folder {full_path} does not exist!")
    return listing_inputs_reader.stage_folder(folder_name)


def available_folders(google_config: GoogleConfig) -> list[str]:
    mount_path = google_config.drive_mount
    if not os.path.isdir(mount_path):
        raise FileNotFoundError(f"Mount path {mount_path} does not exist!")
    return [
        name for name in os.listdir(mount_path)
        if os.path.isdir(os.path.join(mount_path, name))
    ]


def stage_folders(
    folder_names: list[str],
    google_config: GoogleConfig,
    listing_inputs_reader: GSheetsListingInputReader,
) -> int:
    valid_folders = []
    for folder_name in folder_names:
        full_path = gdrive_path(google_config.drive_mount, folder_name)
        if os.path.isdir(full_path):
            valid_folders.append(folder_name)

    return listing_inputs_reader.stage_folders(valid_folders)
