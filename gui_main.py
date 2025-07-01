import sys

from PySide6.QtWidgets import QApplication

from ai.GeminiImageClassifier import GeminiImageClassifier
from config import AppConfig
from ebay.EbayImageUploader import EbayImageUploader
from ebay.EbayListingManager import EbayListingManager
from ebay.EbayOAuthManager import EbayOAuthManager
from gsheets.GSheetsImageStatusPersister import GSheetsImageStatusPersister, PictureUploadResult
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader, InventoryItem
from gsheets.GSheetsListingPersister import GSheetsListingPersister, Listing
from gsheets.GWorkbook import GWorkbook
from gui.main_window import MainWindow


def main():
    config = AppConfig()

    listings_workbook = GWorkbook(config.google, config.google.listings_sheet, Listing.column_names())
    images_workbook = GWorkbook(config.google, config.google.images_sheet, PictureUploadResult.column_names())
    inputs_workbook = GWorkbook(config.google, config.google.inputs_sheet, InventoryItem.column_names())

    ebay_oauth_manager = EbayOAuthManager(config.ebay)
    ebay_oauth_manager.init()

    listing_persister = GSheetsListingPersister(listings_workbook)
    listing_inputs_reader = GSheetsListingInputReader(inputs_workbook)
    picture_persister = GSheetsImageStatusPersister(images_workbook)

    listing_manager = EbayListingManager(ebay_oauth_manager)
    picture_uploader = EbayImageUploader(ebay_oauth_manager)

    ai_classifier = GeminiImageClassifier(config)

    app = QApplication(sys.argv)

    window = MainWindow(
        config.google,
        listing_persister,
        listing_inputs_reader,
        listing_manager,
        picture_uploader,
        picture_persister,
        ai_classifier,
    )
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
