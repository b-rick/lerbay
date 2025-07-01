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

from ai.GeminiImageClassifier import GeminiImageClassifier
from config import GoogleConfig
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader, InventoryItem
from gui.ai_description_progress import AIDescriptionProgressDialog

BATCH_SIZE = 10


class AIDescriptionSelectionDialog(QDialog):
    def __init__(
        self,
        google_config: GoogleConfig,
        listing_inputs_reader: GSheetsListingInputReader,
        ai_classifier: GeminiImageClassifier,
        parent=None,
    ):
        super().__init__(parent)
        self.google_config = google_config
        self.listing_inputs_reader = listing_inputs_reader
        self.ai_classifier = ai_classifier

        self._setup_ui()
        self._load_items_needing_descriptions()

    def _setup_ui(self):
        self.setWindowTitle("Generate AI Descriptions")
        self.setMinimumWidth(700)
        self.setMinimumHeight(400)

        layout = QVBoxLayout(self)

        selection_layout = QHBoxLayout()

        self.select_all_button = QPushButton("Select All")
        self.select_all_button.clicked.connect(self._on_select_all)
        selection_layout.addWidget(self.select_all_button)

        self.clear_selection_button = QPushButton("Clear Selection")
        self.clear_selection_button.clicked.connect(self._on_clear_selection)
        selection_layout.addWidget(self.clear_selection_button)

        selection_layout.addStretch()
        layout.addLayout(selection_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(
            ["", "Image Folder", "Title", "Description"]
        )
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemChanged.connect(self._on_item_changed)
        self.table.doubleClicked.connect(self._on_row_double_clicked)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        header.resizeSection(0, 30)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)

        layout.addWidget(self.table)

        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_button)

        self.generate_button = QPushButton("Generate")
        self.generate_button.setEnabled(False)
        self.generate_button.clicked.connect(self._on_generate_clicked)
        button_layout.addWidget(self.generate_button)

        layout.addLayout(button_layout)

    def _load_items_needing_descriptions(self):
        inputs_df = self.listing_inputs_reader.get_listing_inputs_df()

        needs_description = inputs_df[
            (inputs_df["title"].isna() | (inputs_df["title"] == ""))
            | (inputs_df["description"].isna() | (inputs_df["description"] == ""))
        ]

        self.table.blockSignals(True)
        self.table.setRowCount(len(needs_description))

        for row_idx, (_, row) in enumerate(needs_description.iterrows()):
            checkbox_item = QTableWidgetItem()
            checkbox_item.setFlags(
                Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled
            )
            checkbox_item.setCheckState(Qt.CheckState.Unchecked)

            folder_item = QTableWidgetItem(str(row.get("image_folder", "")))

            title_text = str(row.get("title", "")) or "(empty)"
            title_item = QTableWidgetItem(title_text)

            desc_text = str(row.get("description", "")) or "(empty)"
            if len(desc_text) > 50:
                desc_text = desc_text[:50] + "..."
            description_item = QTableWidgetItem(desc_text)

            self.table.setItem(row_idx, 0, checkbox_item)
            self.table.setItem(row_idx, 1, folder_item)
            self.table.setItem(row_idx, 2, title_item)
            self.table.setItem(row_idx, 3, description_item)

        self.table.blockSignals(False)
        self._update_generate_button()

    def _on_item_changed(self, item: QTableWidgetItem):
        if item.column() == 0:
            self._update_generate_button()

    def _on_row_double_clicked(self, index):
        row = index.row()
        checkbox_item = self.table.item(row, 0)
        if checkbox_item:
            if checkbox_item.checkState() == Qt.CheckState.Checked:
                checkbox_item.setCheckState(Qt.CheckState.Unchecked)
            else:
                checkbox_item.setCheckState(Qt.CheckState.Checked)

    def _on_select_all(self):
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item:
                checkbox_item.setCheckState(Qt.CheckState.Checked)
        self.table.blockSignals(False)
        self._update_generate_button()

    def _on_clear_selection(self):
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item:
                checkbox_item.setCheckState(Qt.CheckState.Unchecked)
        self.table.blockSignals(False)
        self._update_generate_button()

    def _get_checked_count(self) -> int:
        count = 0
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.CheckState.Checked:
                count += 1
        return count

    def _update_generate_button(self):
        count = self._get_checked_count()
        self.generate_button.setEnabled(count > 0)
        if count > 1:
            self.generate_button.setText(f"Generate ({count} items)")
        else:
            self.generate_button.setText("Generate")

    def _get_selected_image_folders(self) -> list[str]:
        folders = []
        for row in range(self.table.rowCount()):
            checkbox_item = self.table.item(row, 0)
            if checkbox_item and checkbox_item.checkState() == Qt.CheckState.Checked:
                folder_item = self.table.item(row, 1)
                if folder_item:
                    folders.append(folder_item.text())
        return folders

    def _on_generate_clicked(self):
        selected_folders = self._get_selected_image_folders()
        if not selected_folders:
            return

        dialog = AIDescriptionProgressDialog(
            selected_folders,
            batch_size=BATCH_SIZE,
            google_config=self.google_config,
            listing_inputs_reader=self.listing_inputs_reader,
            ai_classifier=self.ai_classifier,
            parent=self,
        )
        dialog.exec()
        self._load_items_needing_descriptions()
