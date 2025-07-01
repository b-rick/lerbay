import json
import os
from dataclasses import asdict
from unittest.mock import Mock

import pandas as pd
import pytest

from config import GoogleConfig
from controller import (
    available_folders,
    gdrive_path,
    make_listing,
    stage,
    stage_folders,
    unlisted_items,
    upload,
    upload_folder,
)
from ebay.EbayImageUploader import EbayImageUploader
from ebay.EbayListingManager import EbayListingManager
from gsheets.GSheetsImageStatusPersister import (
    GSheetsImageStatusPersister,
    PictureUploadResult,
    UploadStatus,
)
from gsheets.GSheetsListingInputReader import GSheetsListingInputReader, InventoryItem
from gsheets.GSheetsListingPersister import (
    GSheetsListingPersister,
    Listing,
    ListingStatus,
)
from tests.conftest import InMemoryGWorkbook, create_persister_with_results
from tests.fixtures.ebay_responses import (
    ADD_ITEM_ERROR_XML,
    ADD_ITEM_SUCCESS_XML,
    GET_ITEM_ERROR_XML,
    GET_ITEM_SUCCESS_XML,
    UPLOAD_PICTURE_ERROR_XML,
    UPLOAD_PICTURE_SUCCESS_XML,
)
from utils import is_image_file


@pytest.fixture
def mock_gworkbook():
    return Mock()


@pytest.fixture
def picture_uploader(ebay_oauth_manager):
    from ebay.EbayImageUploader import EbayImageUploader

    return EbayImageUploader(ebay_oauth_manager)


@pytest.fixture
def picture_persister(mock_gworkbook):
    return GSheetsImageStatusPersister(mock_gworkbook)


@pytest.fixture
def listing_persister(mock_gworkbook):
    return GSheetsListingPersister(mock_gworkbook)


@pytest.fixture
def listing_inputs_reader(mock_gworkbook):
    return GSheetsListingInputReader(mock_gworkbook)


@pytest.fixture
def listing_manager(ebay_oauth_manager):
    return EbayListingManager(ebay_oauth_manager)


def create_inventory_item(title: str, **kwargs) -> dict:
    item = InventoryItem(
        image_folder=title.replace(" ", ""),
        title=title,
        description=f"Description for {title}",
        buy_now_price=50.0,
        category="Dresses",
        dress_length="Midi",
        size="M",
        colour="Red",
        brand="Test Brand",
        style="Casual",
        type="Dress",
        department="Women",
        condition="New (With Tags)",
        start_price=1.0,
        reserve_price=0.0,
        listing_duration=10,
        dispatch_time_max=3,
        quantity=1,
        postal_code=2000,
    )

    for key, value in kwargs.items():
        setattr(item, key, value)

    return asdict(item)


def create_listing(title: str, item_id: int = 123456789, **kwargs) -> dict:
    listing = Listing(
        title=title,
        listing_status=ListingStatus.ACTIVE,
        item_id=item_id,
        item_url=f"https://www.ebay.com.au/itm/{item_id}",
        start_time="2025-01-01T10:00:00Z",
    )

    for key, value in kwargs.items():
        setattr(listing, key, value)

    return asdict(listing)


class TestGdrivePath:
    def test_gdrive_path_happy_path(self):
        path = gdrive_path("/home/user/Drive", "/Photos/Item2")
        assert path == "/home/user/Drive/Photos/Item2"


def create_mock_response(status_code, content):
    mock_response = Mock()
    mock_response.status_code = status_code
    mock_response.text = content
    return mock_response


MOCK_RESPONSE_ADD_ITEM_SUCCESS = create_mock_response(200, ADD_ITEM_SUCCESS_XML)
MOCK_RESPONSE_GET_ITEM_SUCCESS = create_mock_response(200, GET_ITEM_SUCCESS_XML)
MOCK_RESPONSE_ADD_ITEM_FAIL = create_mock_response(200, ADD_ITEM_ERROR_XML)
MOCK_RESPONSE_GET_ITEM_FAIL = create_mock_response(200, GET_ITEM_ERROR_XML)
MOCK_RESPONSE_UPLOAD_SUCCESS = create_mock_response(200, UPLOAD_PICTURE_SUCCESS_XML)
MOCK_RESPONSE_UPLOAD_FAILED = create_mock_response(200, UPLOAD_PICTURE_ERROR_XML)

INVENTORY_ITEM = InventoryItem(
    image_folder="Item1",
    title="Test Item",
    description="Test Description",
    buy_now_price=50.0,
    category="Dresses",
    dress_length="Midi",
    size="M",
    colour="Red",
    brand="Test Brand",
    style="Casual",
    type="Dress",
    department="Women",
    condition="New (With Tags)",
    start_price=1.0,
    reserve_price=0.0,
    listing_duration=10,
    dispatch_time_max=3,
    quantity=1,
    postal_code=2000,
)


class TestIsImageFile:
    def test_is_image_file(self):
        assert is_image_file("photo.png") is True
        assert is_image_file("photo.jpg") is True
        assert is_image_file("photo.jpeg") is True
        assert is_image_file("PHOTO.PNG") is True
        assert is_image_file("Photo.Jpg") is True
        assert is_image_file("my_image.JPEG") is True
        assert is_image_file("document.txt") is False
        assert is_image_file("video.mp4") is False
        assert is_image_file("archive.zip") is False
        assert is_image_file("image.gif") is False
        assert is_image_file("file") is False
        assert is_image_file("") is False


class TestUnlistedItems:
    def test_unlisted_items_returns_items_not_yet_listed(self):
        item_a = create_inventory_item("Item A")
        item_b = create_inventory_item("Item B", size="L", colour="Blue")
        item_c = create_inventory_item("Item C", size="S", colour="Black")
        inputs_workbook = InMemoryGWorkbook(pd.DataFrame([item_a, item_b, item_c]))

        listing_a = create_listing("Item A", item_id=111111111)
        listing_b = create_listing("Item B", item_id=222222222)
        listings_workbook = InMemoryGWorkbook(pd.DataFrame([listing_a, listing_b]))

        listing_persister = GSheetsListingPersister(listings_workbook)
        listing_inputs_reader = GSheetsListingInputReader(inputs_workbook)

        unlisted = unlisted_items(listing_persister, listing_inputs_reader)

        assert len(unlisted) == 1
        assert unlisted[0] == "Item C"


class TestUploadFolder:
    def test_upload_folder_happy_path(
        self,
        picture_uploader_with_success_response,
        picture_persister_with_empty_results,
        tmp_path,
    ):
        test_image_1 = tmp_path / "image1.png"
        test_image_1.write_bytes(b"fake_image_data")
        test_image_2 = tmp_path / "image2.jpg"
        test_image_2.write_bytes(b"fake_image_data")

        results = upload_folder(
            picture_uploader_with_success_response,
            picture_persister_with_empty_results,
            str(tmp_path),
        )

        assert len(results) == 2
        assert all(isinstance(r, PictureUploadResult) for r in results)
        assert all(r.status == UploadStatus.SUCCESS for r in results)
        assert results[0].image_name == "image1"
        assert results[1].image_name == "image2"

    def test_upload_folder_already_uploaded_returns_empty(
        self, picture_uploader, tmp_path
    ):
        picture_persister_with_results = create_persister_with_results(str(tmp_path))

        test_image_1 = tmp_path / "image1.png"
        test_image_1.write_bytes(b"fake_image_data")
        test_image_2 = tmp_path / "image2.jpg"
        test_image_2.write_bytes(b"fake_image_data")

        results = upload_folder(
            picture_uploader, picture_persister_with_results, str(tmp_path)
        )

        assert len(results) == 0

    def test_failed_upload_is_retried(
        self, picture_uploader_with_success_response, tmp_path
    ):
        picture_persister_with_results = create_persister_with_results(str(tmp_path))

        test_image_1 = tmp_path / "image1.png"
        test_image_1.write_bytes(b"fake_image_data")
        test_image_2 = tmp_path / "image2.jpg"
        test_image_2.write_bytes(b"fake_image_data")
        test_image_3 = tmp_path / "image3.jpg"
        test_image_3.write_bytes(b"failed image")

        results = upload_folder(
            picture_uploader_with_success_response,
            picture_persister_with_results,
            str(tmp_path),
        )

        assert len(results) == 1
        result = results[0]
        assert result.status == UploadStatus.SUCCESS
        assert isinstance(result, PictureUploadResult)
        assert result.image_name == "image3"

    def test_failed_upload_failure_returns_failed_result(
        self, picture_uploader, tmp_path
    ):
        picture_persister_with_results = create_persister_with_results(str(tmp_path))

        test_image_3 = tmp_path / "image3.jpg"
        test_image_3.write_bytes(b"failed image")

        results = upload_folder(
            picture_uploader, picture_persister_with_results, str(tmp_path)
        )

        assert len(results) == 1
        result = results[0]
        assert result.status == UploadStatus.ERROR
        assert isinstance(result, PictureUploadResult)
        assert result.image_name == "image3.jpg"

    def test_upload_folder_missing_directory(
        self, picture_uploader_with_success_response, picture_persister
    ):
        with pytest.raises(FileNotFoundError) as exc_info:
            upload_folder(
                picture_uploader_with_success_response,
                picture_persister,
                "/non/existent/folder",
            )

        assert "does not exist" in str(exc_info.value)


class TestMakeListing:
    def test_make_listing_success(self, listing_manager, mocker):
        mocker.patch(
            "requests.post",
            side_effect=[
                MOCK_RESPONSE_ADD_ITEM_SUCCESS,
                MOCK_RESPONSE_GET_ITEM_SUCCESS,
            ],
        )

        images = [
            PictureUploadResult(
                status=UploadStatus.SUCCESS,
                image_name="image1",
                image_folder="Item1",
                image_url="https://i.ebayimg.com/image1.jpg",
                image_format="JPEG",
                use_by_date="2025-12-31T23:59:59Z",
                upload_timestamp="2025-01-01T12:00:00Z",
            )
        ]

        result = make_listing(listing_manager, images, INVENTORY_ITEM)

        assert result is not None
        assert result.title == "Test Item"
        assert result.listing_status == ListingStatus.ACTIVE

    def test_make_listing_failed_post(self, listing_manager, mocker):
        mocker.patch("requests.post", side_effect=[MOCK_RESPONSE_ADD_ITEM_FAIL])

        images = [
            PictureUploadResult(
                status=UploadStatus.SUCCESS,
                image_name="image1",
                image_folder="Item1",
                image_url="https://i.ebayimg.com/image1.jpg",
                image_format="JPEG",
                use_by_date="2025-12-31T23:59:59Z",
                upload_timestamp="2025-01-01T12:00:00Z",
            )
        ]

        result = make_listing(listing_manager, images, INVENTORY_ITEM)

        assert result is None

    def test_make_listing_failed_get(self, listing_manager, mocker):
        mocker.patch(
            "requests.post",
            side_effect=[MOCK_RESPONSE_ADD_ITEM_SUCCESS, MOCK_RESPONSE_GET_ITEM_FAIL],
        )

        images = [
            PictureUploadResult(
                status=UploadStatus.SUCCESS,
                image_name="image1",
                image_folder="Item1",
                image_url="https://i.ebayimg.com/image1.jpg",
                image_format="JPEG",
                use_by_date="2025-12-31T23:59:59Z",
                upload_timestamp="2025-01-01T12:00:00Z",
            )
        ]

        result = make_listing(listing_manager, images, INVENTORY_ITEM)

        assert result is None


class TestUpload:
    @pytest.fixture
    def image_path_with_item(self, tmp_path):
        image_path = tmp_path / "Item1"
        os.mkdir(image_path)
        test_image = image_path / "image1.png"
        test_image.write_bytes(b"fake_image_data")
        return image_path

    @pytest.fixture
    def empty_picture_workbook(self):
        return InMemoryGWorkbook(
            pd.DataFrame(
                columns=[
                    "status",
                    "image_name",
                    "image_folder",
                    "image_format",
                    "image_url",
                    "use_by_date",
                    "upload_timestamp",
                ]
            )
        )

    @pytest.fixture
    def empty_listing_workbook(self):
        return InMemoryGWorkbook(
            pd.DataFrame(
                columns=["title", "listing_status", "item_id", "item_url", "start_time"]
            )
        )

    @pytest.fixture
    def google_config_test(self, tmp_path):
        service_account_file = tmp_path / "service_account.json"
        service_account_file.write_text(json.dumps({"type": "service_account"}))
        return GoogleConfig(
            service_account_file=str(service_account_file),
            drive_mount=tmp_path.as_posix() + "/",
        )

    @pytest.fixture
    def listing_input_reader(self):
        return GSheetsListingInputReader(
            InMemoryGWorkbook(pd.DataFrame([INVENTORY_ITEM]))
        )

    @pytest.fixture
    def listing_manager_instance(self, ebay_oauth_manager):
        return EbayListingManager(ebay_oauth_manager)

    @pytest.fixture
    def image_uploader_instance(self, ebay_oauth_manager):
        return EbayImageUploader(ebay_oauth_manager)

    def test_full_upload(
        self,
        mocker,
        image_path_with_item,
        empty_picture_workbook,
        empty_listing_workbook,
        google_config_test,
        listing_input_reader,
        listing_manager_instance,
        image_uploader_instance,
    ):
        mocker.patch(
            "requests.post",
            side_effect=[
                MOCK_RESPONSE_UPLOAD_SUCCESS,
                MOCK_RESPONSE_ADD_ITEM_SUCCESS,
                MOCK_RESPONSE_GET_ITEM_SUCCESS,
            ],
        )

        listing_persister = GSheetsListingPersister(empty_listing_workbook)
        image_persister = GSheetsImageStatusPersister(empty_picture_workbook)
        upload(
            "Test Item",
            google_config_test,
            listing_persister,
            listing_input_reader,
            listing_manager_instance,
            image_uploader_instance,
            image_persister,
        )

        assert len(empty_picture_workbook.df()) == 1
        assert len(empty_listing_workbook.df()) == 1
        listings = listing_persister.get_listings()
        assert len(listings) == 1
        listing = listings[0]
        assert listing.item_id == 123456789
        assert listing.title == "Test Item"
        assert listing.listing_status == ListingStatus.ACTIVE
        assert listing.item_url == "https://www.ebay.com.au/itm/123456789"
        assert listing.start_time == "2025-01-01T10:00:00Z"

    def test_exits_when_listing_exists(
        self,
        image_path_with_item,
        google_config_test,
        listing_input_reader,
        listing_manager_instance,
        image_uploader_instance,
    ):
        picture_workbook = InMemoryGWorkbook(
            pd.DataFrame(
                columns=[
                    "status",
                    "image_name",
                    "image_folder",
                    "image_format",
                    "image_url",
                    "use_by_date",
                    "upload_timestamp",
                ]
            )
        )
        listing_workbook = InMemoryGWorkbook(
            pd.DataFrame(
                [
                    {
                        "item_id": 123456789,
                        "item_url": "https://www.ebay.com.au/itm/123456789",
                        "listing_status": "active",
                        "start_time": "2025-01-01T10:00:00Z",
                        "title": "Test Item",
                    }
                ]
            )
        )

        listing_persister = GSheetsListingPersister(listing_workbook)
        image_persister = GSheetsImageStatusPersister(picture_workbook)
        with pytest.raises(SystemExit) as exc_info:
            upload(
                "Test Item",
                google_config_test,
                listing_persister,
                listing_input_reader,
                listing_manager_instance,
                image_uploader_instance,
                image_persister,
            )

        assert exc_info.typename == "SystemExit"
        assert (
            str(exc_info.value)
            == "Listing for item Test Item (123456789) has already been listed "
            "and is in status: ListingStatus.ACTIVE"
        )

    def test_failure_to_make_listing_does_not_persist(
        self,
        mocker,
        image_path_with_item,
        empty_picture_workbook,
        empty_listing_workbook,
        google_config_test,
        listing_input_reader,
        listing_manager_instance,
        image_uploader_instance,
    ):
        mocker.patch(
            "requests.post",
            side_effect=[MOCK_RESPONSE_UPLOAD_SUCCESS, MOCK_RESPONSE_ADD_ITEM_FAIL],
        )

        listing_persister = GSheetsListingPersister(empty_listing_workbook)
        image_persister = GSheetsImageStatusPersister(empty_picture_workbook)
        upload(
            "Test Item",
            google_config_test,
            listing_persister,
            listing_input_reader,
            listing_manager_instance,
            image_uploader_instance,
            image_persister,
        )

        assert len(empty_listing_workbook.df()) == 0


class TestStage:
    @pytest.fixture
    def inputs_workbook(self):
        item = create_inventory_item("Existing Item")
        return InMemoryGWorkbook(pd.DataFrame([item]))

    @pytest.fixture
    def inputs_reader(self, inputs_workbook):
        return GSheetsListingInputReader(inputs_workbook)

    @pytest.fixture
    def stage_google_config(self, tmp_path):
        service_account_file = tmp_path / "service_account.json"
        service_account_file.write_text(json.dumps({"type": "service_account"}))
        return GoogleConfig(
            service_account_file=str(service_account_file),
            drive_mount=str(tmp_path) + "/",
        )

    def test_stage_existing_folder_returns_false(self, tmp_path, stage_google_config, inputs_workbook, inputs_reader):
        existing_folder = tmp_path / "ExistingItem"
        existing_folder.mkdir()

        result = stage("ExistingItem", stage_google_config, inputs_reader)
        assert result is False
        df = inputs_workbook.df()
        assert len(df) == 1

    def test_stage_adds_row_to_workbook(self, tmp_path, stage_google_config, inputs_workbook, inputs_reader):
        new_folder = tmp_path / "NewFolder"
        new_folder.mkdir()

        result = stage("NewFolder", stage_google_config, inputs_reader)

        assert result is True
        df = inputs_workbook.df()
        assert len(df) == 2
        assert "NewFolder" in df["image_folder"].values

    def test_stage_raises_error_when_folder_does_not_exist(self, stage_google_config, inputs_reader):
        with pytest.raises(FileNotFoundError) as exc_info:
            stage("NonExistentFolder", stage_google_config, inputs_reader)

        assert "does not exist" in str(exc_info.value)


class TestAvailableFolders:
    @pytest.fixture
    def folders_google_config(self, tmp_path):
        service_account_file = tmp_path / "service_account.json"
        service_account_file.write_text(json.dumps({"type": "service_account"}))
        return GoogleConfig(
            service_account_file=str(service_account_file),
            drive_mount=str(tmp_path),
        )

    def test_returns_list_of_folders(self, tmp_path, folders_google_config):
        (tmp_path / "Folder1").mkdir()
        (tmp_path / "Folder2").mkdir()
        (tmp_path / "Folder3").mkdir()
        (tmp_path / "file.txt").write_text("content")

        result = available_folders(folders_google_config)

        assert len(result) == 3
        assert "Folder1" in result
        assert "Folder2" in result
        assert "Folder3" in result

    def test_returns_empty_list_when_no_folders(self, tmp_path, folders_google_config):
        (tmp_path / "file.txt").write_text("content")

        result = available_folders(folders_google_config)

        assert result == []

    def test_raises_error_when_mount_path_does_not_exist(self, tmp_path):
        service_account_file = tmp_path / "service_account.json"
        service_account_file.write_text(json.dumps({"type": "service_account"}))
        config = GoogleConfig(
            service_account_file=str(service_account_file),
            drive_mount="/nonexistent/path",
        )

        with pytest.raises(FileNotFoundError) as exc_info:
            available_folders(config)

        assert "does not exist" in str(exc_info.value)


class TestStageFolders:
    @pytest.fixture
    def inputs_workbook(self):
        item = create_inventory_item("Existing Item")
        return InMemoryGWorkbook(pd.DataFrame([item]))

    @pytest.fixture
    def inputs_reader(self, inputs_workbook):
        return GSheetsListingInputReader(inputs_workbook)

    @pytest.fixture
    def bulk_google_config(self, tmp_path):
        service_account_file = tmp_path / "service_account.json"
        service_account_file.write_text(json.dumps({"type": "service_account"}))
        return GoogleConfig(
            service_account_file=str(service_account_file),
            drive_mount=str(tmp_path) + "/",
        )

    def test_stage_folders_bulk_returns_count(self, tmp_path, bulk_google_config, inputs_reader):
        (tmp_path / "Folder1").mkdir()
        (tmp_path / "Folder2").mkdir()
        (tmp_path / "Folder3").mkdir()

        result = stage_folders(["Folder1", "Folder2", "Folder3"], bulk_google_config, inputs_reader)

        assert result == 3

    def test_stage_folders_skips_nonexistent(self, tmp_path, bulk_google_config, inputs_reader):
        (tmp_path / "Folder1").mkdir()

        result = stage_folders(["Folder1", "NonExistent"], bulk_google_config, inputs_reader)

        assert result == 1

    def test_stage_folders_skips_already_staged(self, tmp_path, bulk_google_config, inputs_workbook, inputs_reader):
        (tmp_path / "ExistingItem").mkdir()
        (tmp_path / "NewFolder").mkdir()

        result = stage_folders(["ExistingItem", "NewFolder"], bulk_google_config, inputs_reader)

        assert result == 1
        df = inputs_workbook.df()
        assert len(df) == 2  # Original + 1 new

    def test_stage_folders_adds_all_rows_in_bulk(self, tmp_path, bulk_google_config, inputs_workbook, inputs_reader):
        (tmp_path / "Folder1").mkdir()
        (tmp_path / "Folder2").mkdir()

        stage_folders(["Folder1", "Folder2"], bulk_google_config, inputs_reader)

        df = inputs_workbook.df()
        assert len(df) == 3  # Original + 2 new
        assert "Folder1" in df["image_folder"].values
        assert "Folder2" in df["image_folder"].values
