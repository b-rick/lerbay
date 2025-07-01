from PySide6.QtWidgets import (
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ai.GeminiImageClassifier import GeminiImageClassifier
from config import GoogleConfig
from ebay.EbayImageUploader import EbayImageUploader
from ebay.EbayListingManager import EbayListingManager
from gsheets.GSheetsImageStatusPersister import GSheetsImageStatusPersister
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader
from gsheets.GSheetsListingPersister import GSheetsListingPersister
from gui.ai_description_dialog import AIDescriptionSelectionDialog
from gui.item_selection import ItemSelectionDialog
from gui.listings_view import ListingsViewDialog
from gui.refresh import RefreshProgressDialog
from gui.staging import FolderStagingDialog


class MainWindow(QMainWindow):
    def __init__(
        self,
        google_config: GoogleConfig,
        listing_persister: GSheetsListingPersister,
        listing_inputs_reader: GSheetsListingInputReader,
        listing_manager: EbayListingManager,
        picture_uploader: EbayImageUploader,
        picture_persister: GSheetsImageStatusPersister,
        ai_classifier: GeminiImageClassifier,
    ):
        super().__init__()
        self.google_config = google_config
        self.listing_persister = listing_persister
        self.listing_inputs_reader = listing_inputs_reader
        self.listing_manager = listing_manager
        self.picture_uploader = picture_uploader
        self.picture_persister = picture_persister
        self.ai_classifier = ai_classifier

        self._setup_ui()

    def _setup_ui(self):
        self.setWindowTitle("LREbay Control Gui")
        self.setMinimumWidth(300)
        self.setMinimumHeight(200)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)
        layout.addStretch()

        self.upload_button = QPushButton("Upload")
        self.upload_button.setMinimumHeight(50)
        self.upload_button.clicked.connect(self._on_upload_clicked)
        layout.addWidget(self.upload_button)

        self.view_listings_button = QPushButton("View Listings")
        self.view_listings_button.setMinimumHeight(50)
        self.view_listings_button.clicked.connect(self._on_view_listings_clicked)
        layout.addWidget(self.view_listings_button)

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setMinimumHeight(50)
        self.refresh_button.clicked.connect(self._on_refresh_button_clicked)
        layout.addWidget(self.refresh_button)

        self.stage_button = QPushButton("Stage")
        self.stage_button.setMinimumHeight(50)
        self.stage_button.clicked.connect(self._on_stage_button_clicked)
        layout.addWidget(self.stage_button)

        self.generate_descriptions_button = QPushButton("Generate Descriptions")
        self.generate_descriptions_button.setMinimumHeight(50)
        self.generate_descriptions_button.clicked.connect(
            self._on_generate_descriptions_clicked
        )
        layout.addWidget(self.generate_descriptions_button)

        layout.addStretch()

    def _on_upload_clicked(self):
        dialog = ItemSelectionDialog(
            self.google_config,
            self.listing_persister,
            self.listing_inputs_reader,
            self.listing_manager,
            self.picture_uploader,
            self.picture_persister,
            parent=self,
        )
        dialog.exec()

    def _on_view_listings_clicked(self):
        dialog = ListingsViewDialog(
            self.listing_persister,
            parent=self,
        )
        dialog.exec()

    def _on_refresh_button_clicked(self):
        dialog = RefreshProgressDialog(
            self.listing_persister,
            self.listing_manager,
            parent=self,
        )
        dialog.exec()

    def _on_stage_button_clicked(self):
        dialog = FolderStagingDialog(
            self.google_config,
            self.listing_inputs_reader,
            parent=self,
        )
        dialog.exec()

    def _on_generate_descriptions_clicked(self):
        dialog = AIDescriptionSelectionDialog(
            self.google_config,
            self.listing_inputs_reader,
            self.ai_classifier,
            parent=self,
        )
        dialog.exec()
