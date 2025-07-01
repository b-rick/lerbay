import pytest

from gsheets.GSheetsListingInputReader import GSheetsListingInputReader, InventoryItem
from tests.conftest import InMemoryGWorkbook
from tests.fixtures.gsheets_data import LISTING_INPUT_DF, LISTING_INPUT_ROW


class TestInventoryItem:
    def test_inventory_item_item_specifics(self):
        item = InventoryItem.from_dict(LISTING_INPUT_ROW)
        specifics = item.item_specifics()

        assert specifics["Department"] == "Women"
        assert specifics["Style"] == "Casual"
        assert specifics["Brand"] == "Test Brand"
        assert specifics["Size"] == "M"
        assert specifics["Colour"] == "Red"
        assert specifics["Type"] == "Dress"

    def test_inventory_item_main_content(self):
        item = InventoryItem.from_dict(LISTING_INPUT_ROW)
        content = item.main_content()

        assert content["Title"] == "Test Dress"
        assert content["Description"] == "A beautiful dress"
        assert content["Country"] == "AU"
        assert content["Currency"] == "AUD"
        assert content["DispatchTimeMax"] == 3
        assert content["ListingDuration"] == "Days_10"
        assert content["ListingType"] == "Chinese"
        assert content["Quantity"] == 1
        assert content["StartPrice"] == 99.99
        assert content["BuyItNowPrice"] == 150.00
        assert content["ConditionID"] == 1000  # New (With Tags)
        assert content["PrimaryCategory"]["CategoryID"] == 63861  # Dresses


class TestGSheetsListingInputReader:
    @pytest.fixture
    def workbook(self):
        return InMemoryGWorkbook(LISTING_INPUT_DF.copy())

    @pytest.fixture
    def reader(self, workbook):
        return GSheetsListingInputReader(workbook)

    def test_get_listing_by_title_happy_path(self, reader):
        item = reader.get_listing_input_by_title("Test Item 1")

        assert item is not None
        assert item.title == "Test Item 1"
        assert item.description == "A great test item"

    def test_get_listing_by_title_unhappy_path(self, reader):
        item = reader.get_listing_input_by_title("Non-existent Item")

        assert item is None

    def test_get_listing_inputs_by_titles_happy_path(self, reader):
        item = reader.get_listing_inputs_by_titles(["Test Item 1", "Test Item 2"])

        assert item is not None
        assert item.title == "Test Item 1"

    def test_get_listing_inputs_by_titles_unhappy_path(self, reader):
        item = reader.get_listing_inputs_by_titles(["Non-existent Item"])

        assert item is None

    def test_folder_exists_returns_true_when_folder_exists(self, reader):
        exists = reader.folder_exists("Item1")

        assert exists is True

    def test_folder_exists_returns_false_when_folder_does_not_exist(self, reader):
        exists = reader.folder_exists("NonExistentFolder")

        assert exists is False

    def test_folder_exists_returns_false_when_df_is_empty(self):
        empty_df = LISTING_INPUT_DF.iloc[0:0].copy()
        workbook = InMemoryGWorkbook(empty_df)
        reader = GSheetsListingInputReader(workbook)

        exists = reader.folder_exists("AnyFolder")

        assert exists is False

    def test_stage_folders_bulk_adds_multiple_rows(self, workbook, reader):
        result = reader.stage_folders(["NewFolder1", "NewFolder2"])

        assert result == 2
        df = workbook.df()
        assert len(df) == 4  # Original 2 + 2 new
        assert "NewFolder1" in df["image_folder"].values
        assert "NewFolder2" in df["image_folder"].values

    def test_stage_folders_skips_existing(self, workbook, reader):
        result = reader.stage_folders(["Item1", "NewFolder"])

        assert result == 1
        df = workbook.df()
        assert len(df) == 3  # Original 2 + 1 new

    def test_stage_folders_all_existing_returns_zero(self, workbook, reader):
        result = reader.stage_folders(["Item1", "Item2"])

        assert result == 0
        df = workbook.df()
        assert len(df) == 2  # No change
