from config import AppConfig
from controller import upload
from ebay.EbayImageUploader import EbayImageUploader
from ebay.EbayListingManager import EbayListingManager
from ebay.EbayOAuthManager import EbayOAuthManager
from gsheets.GSheetsImageStatusPersister import GSheetsImageStatusPersister, PictureUploadResult
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader, InventoryItem
from gsheets.GSheetsListingPersister import GSheetsListingPersister, Listing
from gsheets.GWorkbook import GWorkbook

if __name__ == "__main__":
    config = AppConfig()

    listings_workbook = GWorkbook(config.google, config.google.listings_sheet, Listing.column_names())
    images_workbook = GWorkbook(config.google, config.google.images_sheet, PictureUploadResult.column_names())
    inputs_workbook = GWorkbook(config.google, config.google.inputs_sheet, InventoryItem.column_names())

    ebay_oauth_manager = EbayOAuthManager(config.ebay)
    ebay_oauth_manager.init()

    gsheets_listing_persister = GSheetsListingPersister(listings_workbook)
    gsheets_listing_input_reader = GSheetsListingInputReader(inputs_workbook)
    gsheets_image_status_persister = GSheetsImageStatusPersister(images_workbook)

    ebay_listing_manager = EbayListingManager(ebay_oauth_manager)
    ebay_image_uploader = EbayImageUploader(ebay_oauth_manager)

    ITEM_TITLE = "Moss Green Sweater"
    upload(
        ITEM_TITLE,
        config.google,
        gsheets_listing_persister,
        gsheets_listing_input_reader,
        ebay_listing_manager,
        ebay_image_uploader,
        gsheets_image_status_persister,
    )
