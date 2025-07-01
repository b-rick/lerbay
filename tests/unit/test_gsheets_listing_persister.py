import pytest

from gsheets.GSheetsListingPersister import (
    GSheetsListingPersister,
    Listing,
    ListingStatus,
)
from tests.conftest import InMemoryGWorkbook
from tests.fixtures.gsheets_data import LISTING_OUTPUT_DF


class TestListingStatus:
    def test_listing_status_from_value(self):
        assert ListingStatus.from_value("active") == ListingStatus.ACTIVE
        assert ListingStatus.from_value("Active") == ListingStatus.ACTIVE
        assert ListingStatus.from_value("ACTIVE") == ListingStatus.ACTIVE
        assert ListingStatus.from_value("inactive") == ListingStatus.INACTIVE
        assert ListingStatus.from_value("scheduled") == ListingStatus.SCHEDULED


class TestListing:
    def test_listing_from_dict_unhappy_path(self):
        data = {
            "title": "Test Item",
            "listing_status": "unknown_status",
            "item_id": "123456789",
            "item_url": "https://www.ebay.com.au/itm/123456789",
            "start_time": "2025-01-01T10:00:00Z",
        }

        listing = Listing.from_dict(data)
        assert listing.title == "Test Item"
        assert listing.listing_status == ListingStatus.INACTIVE
        assert listing.item_id == 123456789
        assert listing.item_url == "https://www.ebay.com.au/itm/123456789"
        assert listing.start_time == "2025-01-01T10:00:00Z"


class TestGSheetsListingPersister:
    @pytest.fixture
    def workbook(self):
        return InMemoryGWorkbook(LISTING_OUTPUT_DF.copy())

    @pytest.fixture
    def persister(self, workbook):
        return GSheetsListingPersister(workbook)

    def test_get_listing_by_title(self, persister):
        listing = persister.get_listing_by_title("Test Item 1")

        assert listing is not None
        assert listing.title == "Test Item 1"
        assert listing.item_id == 123456789
        assert listing.listing_status == ListingStatus.ACTIVE

    def test_get_listing_by_title_missing_data(self, persister):
        listing = persister.get_listing_by_title("Non-existent Item")

        assert listing is None

    def test_get_listing_by_item_id(self, persister):
        listing = persister.get_listing_by_item_id(123456789)

        assert listing is not None
        assert listing.item_id == 123456789
        assert listing.title == "Test Item 1"

    def test_get_listing_by_item_id_missing_data(self, persister):
        listing = persister.get_listing_by_item_id(999999999)

        assert listing is None

    def test_get_listings(self, persister):
        listings = persister.get_listings()

        assert len(listings) == 2
        assert listings[0].title == "Test Item 1"
        assert listings[1].title == "Listed Item 2"

    def test_persist_listing(self, persister, workbook):
        listing = Listing(
            title="New Item",
            listing_status=ListingStatus.ACTIVE,
            item_id=123456789,
            item_url="https://www.ebay.com.au/itm/123456789",
            start_time="2025-01-01T10:00:00Z",
        )

        persister.persist(listing)

        df = workbook.df()
        assert len(df) == 3
        new_row = df.iloc[-1]
        assert new_row["title"] == "New Item"
        assert new_row["listing_status"] == "active"
        assert new_row["item_id"] == 123456789

    def test_remove_listing(self, persister, workbook):
        assert persister.get_listing_by_item_id(123456789) is not None

        persister.remove(123456789)
        df = workbook.df()

        assert len(df) == 1
        assert persister.get_listing_by_item_id(123456789) is None
        assert persister.get_listing_by_item_id(987654321) is not None

    def test_remove_listing_not_found(self, persister, workbook):
        original_count = len(workbook.df())

        persister.remove(999999999)

        assert len(workbook.df()) == original_count

    def test_update_listing(self, persister, workbook):
        original_listing = persister.get_listing_by_item_id(123456789)

        updated_listing = Listing(
            title=original_listing.title,
            listing_status=ListingStatus.INACTIVE,
            item_id=999999999,
            item_url="https://www.ebay.com.au/itm/999999999",
            start_time="2025-02-01T10:00:00Z",
        )

        persister.update(updated_listing)
        df = workbook.df()

        assert len(df) == 2
        result = persister.get_listing_by_item_id(999999999)

        assert result.title == original_listing.title
        assert result.item_id != original_listing.item_id
        assert result.listing_status == ListingStatus.INACTIVE
        assert result.start_time == "2025-02-01T10:00:00Z"

    def test_update_listing_not_found(self, persister, workbook):
        original_count = len(workbook.df())

        non_existent_listing = Listing(
            title="Non-existent",
            listing_status=ListingStatus.ACTIVE,
            item_id=999999999,
            item_url="https://www.ebay.com.au/itm/999999999",
            start_time="2025-01-01T10:00:00Z",
        )

        persister.update(non_existent_listing)

        assert len(workbook.df()) == original_count
        assert persister.get_listing_by_item_id(999999999) is None
