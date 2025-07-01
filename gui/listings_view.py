import webbrowser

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

from gsheets.GSheetsListingPersister import GSheetsListingPersister


class ListingsViewDialog(QDialog):
    def __init__(
        self,
        listing_persister: GSheetsListingPersister,
        parent=None,
    ):
        super().__init__(parent)
        self.listing_persister = listing_persister

        self._setup_ui()
        self._load_listings()

    def _setup_ui(self):
        self.setWindowTitle("View Listings")
        self.setMinimumWidth(800)
        self.setMinimumHeight(500)

        layout = QVBoxLayout(self)

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(
            ["Title", "Status", "Item ID", "URL", "Start Time"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.cellDoubleClicked.connect(self._on_cell_double_clicked)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)

        layout.addWidget(self.table)

        button_layout = QHBoxLayout()
        button_layout.addStretch()

        self.open_button = QPushButton("Open in Browser")
        self.open_button.setEnabled(False)
        self.open_button.clicked.connect(self._on_open_clicked)
        button_layout.addWidget(self.open_button)

        self.close_button = QPushButton("Close")
        self.close_button.clicked.connect(self.accept)
        button_layout.addWidget(self.close_button)

        layout.addLayout(button_layout)

        self.table.selectionModel().selectionChanged.connect(self._on_selection_changed)

    def _load_listings(self):
        listings = self.listing_persister.get_listings()

        self.table.setRowCount(len(listings))

        for row_idx, listing in enumerate(listings):
            title_item = QTableWidgetItem(listing.title)
            status_item = QTableWidgetItem(listing.listing_status.value)
            item_id_item = QTableWidgetItem(str(listing.item_id))

            url_item = QTableWidgetItem(listing.item_url)
            url_item.setForeground(Qt.GlobalColor.blue)

            start_time_item = QTableWidgetItem(listing.start_time or "")

            self.table.setItem(row_idx, 0, title_item)
            self.table.setItem(row_idx, 1, status_item)
            self.table.setItem(row_idx, 2, item_id_item)
            self.table.setItem(row_idx, 3, url_item)
            self.table.setItem(row_idx, 4, start_time_item)

    def _on_selection_changed(self):
        has_selection = len(self.table.selectedItems()) > 0
        self.open_button.setEnabled(has_selection)

    def _get_selected_url(self) -> str | None:
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows:
            return None
        row_idx = selected_rows[0].row()
        url_item = self.table.item(row_idx, 3)
        return url_item.text() if url_item else None

    def _on_open_clicked(self):
        url = self._get_selected_url()
        if url:
            webbrowser.open(url)

    def _on_cell_double_clicked(self, row: int, column: int):
        url_item = self.table.item(row, 3)
        if url_item:
            webbrowser.open(url_item.text())
