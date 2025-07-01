from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from config import MAX_CONCURRENT_UPLOADS, GoogleConfig
from ebay.EbayImageUploader import EbayImageUploader
from ebay.EbayListingManager import EbayListingManager
from gsheets.GSheetsImageStatusPersister import GSheetsImageStatusPersister
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader, InventoryItem
from gsheets.GSheetsListingPersister import GSheetsListingPersister
from gui.upload_progress import MultiUploadProgressDialog


class ItemSelectionDialog(QDialog):
    def __init__(
        self,
        google_config: GoogleConfig,
        listing_persister: GSheetsListingPersister,
        listing_inputs_reader: GSheetsListingInputReader,
        listing_manager: EbayListingManager,
        picture_uploader: EbayImageUploader,
        picture_persister: GSheetsImageStatusPersister,
        parent=None,
    ):
        super().__init__(parent)
        self.google_config = google_config
        self.listing_persister = listing_persister
        self.listing_inputs_reader = listing_inputs_reader
        self.listing_manager = listing_manager
        self.picture_uploader = picture_uploader
        self.picture_persister = picture_persister

        self._setup_ui()
        self._load_unlisted_items()

    def _setup_ui(self):
        self.setWindowTitle("Select Items to Upload")
        self.setMinimumWidth(750)
        self.setMinimumHeight(400)

        layout = QVBoxLayout(self)

        # Selection buttons row
        selection_layout = QHBoxLayout()

        self.select_all_button = QPushButton("Select All")
        self.select_all_button.clicked.connect(self._on_select_all)
        selection_layout.addWidget(self.select_all_button)

        self.clear_selection_button = QPushButton("Clear Selection")
        self.clear_selection_button.clicked.connect(self._on_clear_selection)
        selection_layout.addWidget(self.clear_selection_button)

        selection_layout.addStretch()
        layout.addLayout(selection_layout)

        # Table with checkbox column
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(
            ["", "Title", "Description", "Image Folder"]
        )
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemChanged.connect(self._on_item_changed)
        self.table.doubleClicked.connect(self._on_row_double_clicked)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.resizeSection(0, 30)  # Checkbox column width
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)

        layout.addWidget(self.table)

        # Bottom buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)

        self.upload_button = QPushButton("Upload")
        self.upload_button.setEnabled(False)
        self.upload_button.clicked.connect(self._on_upload_clicked)
        button_layout.addWidget(self.upload_button)

        layout.addLayout(button_layout)

    def _load_unlisted_items(self):
        inputs_df = self.listing_inputs_reader.get_listing_inputs_df()
        listings_df = self.listing_persister.get_listings_df()
        listed_titles = listings_df["title"]

        unlisted_df = inputs_df[~inputs_df["title"].isin(listed_titles)]

        self.table.blockSignals(True)
        self.table.setRowCount(len(unlisted_df))

        for row_idx, (_, row) in enumerate(unlisted_df.iterrows()):
            # Checkbox item
            checkbox_item = QTableWidgetItem()
            checkbox_item.setFlags(
                Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled
            )
            checkbox_item.setCheckState(Qt.CheckState.Unchecked)

            title_item = QTableWidgetItem(str(row.get("title", "")))
            description = str(row.get("description", ""))
            if len(description) > 100:
                description = description[:100] + "..."
            description_item = QTableWidgetItem(description)
            folder_item = QTableWidgetItem(str(row.get("image_folder", "")))

            self.table.setItem(row_idx, 0, checkbox_item)
            self.table.setItem(row_idx, 1, title_item)
            self.table.setItem(row_idx, 2, description_item)
            self.table.setItem(row_idx, 3, folder_item)

        self.table.blockSignals(False)
        self._update_upload_button()

    def _on_item_changed(self, item: QTableWidgetItem):
        """Handle checkbox state changes."""
        if item.column() == 0:  # Checkbox column
            self._update_upload_button()

    def _on_row_double_clicked(self, index):
        """Toggle checkbox on double-click."""
        row = index.row()
        checkbox_item = self.table.item(row, 0)
        if checkbox_item:
            if checkbox_item.checkState() == Qt.CheckState.Checked:
                checkbox_item.setCheckState(Qt.CheckState.Unchecked)
            else:
                checkbox_item.setCheckState(Qt.CheckState.Checked)

    def _on_select_all(self):
        """Select all items with titles."""
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            title_item = self.table.item(row, 1)
            if checkbox_item and title_item and title_item.text():
                checkbox_item.setCheckState(Qt.CheckState.Checked)
        self.table.blockSignals(False)
        self._update_upload_button()

    def _on_clear_selection(self):
        """Clear all selections."""
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item:
                checkbox_item.setCheckState(Qt.CheckState.Unchecked)
        self.table.blockSignals(False)
        self._update_upload_button()

    def _get_checked_count(self) -> int:
        """Returns the number of checked items."""
        count = 0
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.CheckState.Checked:
                count += 1
        return count

    def _update_upload_button(self):
        """Update the upload button text and enabled state."""
        count = self._get_checked_count()
        self.upload_button.setEnabled(count > 0)
        if count > 1:
            self.upload_button.setText(f"Upload ({count} items)")
        else:
            self.upload_button.setText("Upload")

    def _get_selected_titles(self) -> list[str]:
        """Returns list of checked item titles."""
        titles = []
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.CheckState.Checked:
                title_item = self.table.item(row, 1)  # Title is now column 1
                if title_item:
                    titles.append(title_item.text())
        return titles

    def _on_upload_clicked(self):
        selected_titles = self._get_selected_titles()
        if not selected_titles:
            return

        dialog = MultiUploadProgressDialog(
            selected_titles,
            max_concurrent=MAX_CONCURRENT_UPLOADS,
            google_config=self.google_config,
            listing_persister=self.listing_persister,
            listing_inputs_reader=self.listing_inputs_reader,
            listing_manager=self.listing_manager,
            picture_uploader=self.picture_uploader,
            picture_persister=self.picture_persister,
            parent=self,
        )
        dialog.exec()
        self._load_unlisted_items()
