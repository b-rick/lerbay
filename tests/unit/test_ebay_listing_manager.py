from unittest.mock import Mock

import pytest
import xmltodict

from ebay.EbayListingManager import (
    EbayListingManager,
    _extract_errors,
    _parse_add_item_response,
)
from gsheets.GSheetsImageStatusPersister import PictureUploadResult, UploadStatus
from gsheets.GSheetsListingPersister import ListingStatus
from tests.fixtures.ebay_responses import (
    ADD_ITEM_ERROR_XML,
    ADD_ITEM_MULTIPLE_ERRORS_XML,
    ADD_ITEM_SUCCESS_XML,
    ADD_ITEM_WARNING_XML,
    GET_ITEM_ERROR_XML,
    GET_ITEM_SUCCESS_XML,
)


class TestEbayListingManager:
    @pytest.fixture
    def oauth_manager(self):
        mock = Mock()
        mock.access_token = "test_access_token"
        mock.config.api_base_url = "https://api.ebay.com"
        mock.config.client_id = "test_client_id"
        mock.config.dev_id = "test_dev_id"
        mock.config.client_secret = "test_client_secret"
        return mock

    @pytest.fixture
    def listing_manager(self, oauth_manager):
        return EbayListingManager(oauth_manager)

    @pytest.fixture
    def sample_listing_content(self):
        return {
            "Title": "Test Item",
            "Description": "A test item",
            "PrimaryCategory": {"CategoryID": "185098"},
            "Country": "AU",
            "Currency": "AUD",
            "StartPrice": "99.99",
            "Quantity": 1,
            "ConditionID": 1000,
            "PictureDetails": {},
        }

    @pytest.fixture
    def sample_item_specifics(self):
        return {
            "Brand": "Test Brand",
            "Size": "M",
            "Color": "Red",
        }

    @pytest.fixture
    def sample_images(self):
        return [
            PictureUploadResult(
                status=UploadStatus.SUCCESS,
                image_name="test_image_1",
                image_folder="Item1",
                image_format="JPEG",
                image_url="https://i.ebayimg.com/image1.jpg",
                use_by_date="2025-12-31T23:59:59Z",
                upload_timestamp="2025-01-01T12:00:00Z",
            ),
            PictureUploadResult(
                status=UploadStatus.SUCCESS,
                image_name="test_image_2",
                image_folder="Item1",
                image_format="JPEG",
                image_url="https://i.ebayimg.com/image2.jpg",
                use_by_date="2025-12-31T23:59:59Z",
                upload_timestamp="2025-01-01T12:00:00Z",
            ),
        ]

    def test_post_listing_happy_path(
        self,
        listing_manager,
        sample_listing_content,
        sample_item_specifics,
        sample_images,
        mocker,
    ):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = ADD_ITEM_SUCCESS_XML
        mocker.patch("requests.post", return_value=mock_response)

        result = listing_manager.post_listing(
            sample_listing_content, sample_item_specifics, sample_images
        )

        assert result.success is True
        assert result.item_id == 123456789

    def test_post_listing_http_error(
        self, listing_manager, sample_listing_content, sample_item_specifics, mocker
    ):
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Server Error"
        mocker.patch("requests.post", return_value=mock_response)

        with pytest.raises(Exception) as exception:
            listing_manager.post_listing(
                sample_listing_content, sample_item_specifics, []
            )

        assert str(exception.value) == "HTTP Error 500: Server Error"

    def test_post_listing_api_failure_returns_errors(
        self, listing_manager, sample_listing_content, sample_item_specifics, mocker
    ):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = ADD_ITEM_MULTIPLE_ERRORS_XML
        mocker.patch("requests.post", return_value=mock_response)

        result = listing_manager.post_listing(
            sample_listing_content, sample_item_specifics, []
        )

        assert result.success is False
        assert result.item_id is None
        assert len(result.errors) == 2

        error_messages = result.get_error_messages()
        assert len(error_messages) == 1

    def test_post_listing_warning_still_succeeds(
        self, listing_manager, sample_listing_content, sample_item_specifics, mocker
    ):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = ADD_ITEM_WARNING_XML
        mocker.patch("requests.post", return_value=mock_response)

        result = listing_manager.post_listing(
            sample_listing_content, sample_item_specifics, []
        )

        assert result.success is True
        assert result.item_id == 987654321
        assert len(result.errors) == 1
        assert result.errors[0].severity == "Warning"

    def test_get_listing_status_happy_path(self, listing_manager, mocker):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = GET_ITEM_SUCCESS_XML
        mocker.patch("requests.post", return_value=mock_response)

        listing = listing_manager.get_listing_status(123456789)

        assert listing is not None
        assert listing.item_id == "123456789"
        assert listing.title == "Test Item"
        assert listing.listing_status == ListingStatus.ACTIVE

    def test_get_listing_status_item_does_not_exist(self, listing_manager, mocker):
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = GET_ITEM_ERROR_XML

        listing = listing_manager.get_listing_status(999999999)

        assert listing is None

    def test_build_headers(self, listing_manager):
        headers = listing_manager._build_headers("AddItem")

        assert headers["X-EBAY-API-SITEID"] == "15"
        assert headers["X-EBAY-API-COMPATIBILITY-LEVEL"] == "1421"
        assert headers["X-EBAY-API-CALL-NAME"] == "AddItem"
        assert headers["X-EBAY-API-IAF-TOKEN"] == "test_access_token"
        assert headers["X-EBAY-API-APP-NAME"] == "test_client_id"
        assert headers["X-EBAY-API-DEV-NAME"] == "test_dev_id"
        assert headers["X-EBAY-API-CERT-NAME"] == "test_client_secret"

    def test_build_item_specifics_from_dict(self):
        specifics = {"Brand": "Test", "Size": "M", "Color": "Red"}

        result = EbayListingManager.build_item_specifics(specifics)

        assert result.tag == "ItemSpecifics"
        assert len(result) == 3

        first_nv = result[0]
        assert first_nv[0].text == "Brand"
        assert first_nv[1].text == "Test"

    def test_build_item_specifics_from_list(self):
        specifics = [
            {"Name": "Brand", "Value": "Test"},
            {"Name": "Size", "Value": "M"},
        ]

        result = EbayListingManager.build_item_specifics(specifics)

        assert result.tag == "ItemSpecifics"
        assert len(result) == 2


class TestAddItemResponseParsing:
    def test_parse_success_response(self):
        response = xmltodict.parse(ADD_ITEM_SUCCESS_XML)
        result = _parse_add_item_response(response)

        assert result.success is True
        assert result.item_id == 123456789
        assert result.errors is None or len(result.errors) == 0

    def test_parse_failure_single_error(self):
        response = xmltodict.parse(ADD_ITEM_ERROR_XML)
        result = _parse_add_item_response(response)

        assert result.success is False
        assert result.item_id is None
        assert len(result.errors) == 1
        assert result.errors[0].error_code == "1"
        assert result.errors[0].long_message == "Invalid image format"

    def test_parse_failure_multiple_errors(self):
        response = xmltodict.parse(ADD_ITEM_MULTIPLE_ERRORS_XML)
        result = _parse_add_item_response(response)

        assert result.success is False
        assert result.item_id is None
        assert len(result.errors) == 2

        assert result.errors[0].severity == "Warning"
        assert result.errors[0].error_code == "21917236"

        assert result.errors[1].severity == "Error"
        assert result.errors[1].error_code == "240"

    def test_parse_warning_with_item_id(self):
        response = xmltodict.parse(ADD_ITEM_WARNING_XML)
        result = _parse_add_item_response(response)

        assert result.success is True
        assert result.item_id == 987654321
        assert len(result.errors) == 1
        assert result.errors[0].severity == "Warning"

    def test_get_error_messages_filters_warnings(self):
        response = xmltodict.parse(ADD_ITEM_MULTIPLE_ERRORS_XML)
        result = _parse_add_item_response(response)

        error_messages = result.get_error_messages()

        assert len(error_messages) == 1
        assert "can't be listed" in error_messages[0]

    def test_get_error_messages_empty_on_success(self):
        response = xmltodict.parse(ADD_ITEM_SUCCESS_XML)
        result = _parse_add_item_response(response)

        assert result.get_error_messages() == []


class TestExtractErrors:
    def test_extract_errors_single_error_dict(self):
        response = {
            "Errors": {
                "Error": {
                    "ErrorCode": "123",
                    "ShortMessage": "Error",
                    "LongMessage": "Long error",
                    "SeverityCode": "Error",
                }
            }
        }
        errors = _extract_errors(response)

        assert len(errors) == 1
        assert errors[0].error_code == "123"

    def test_extract_errors_multiple_errors_list(self):
        response = {
            "Errors": {
                "Error": [
                    {
                        "ErrorCode": "1",
                        "ShortMessage": "E1",
                        "LongMessage": "Error 1",
                        "SeverityCode": "Error",
                    },
                    {
                        "ErrorCode": "2",
                        "ShortMessage": "E2",
                        "LongMessage": "Error 2",
                        "SeverityCode": "Warning",
                    },
                ]
            }
        }
        errors = _extract_errors(response)

        assert len(errors) == 2

    def test_extract_errors_missing_fields(self):
        response = {"Errors": {"Error": {"ErrorCode": "123"}}}
        errors = _extract_errors(response)

        assert len(errors) == 1
        assert errors[0].error_code == "123"
        assert errors[0].short_message == ""
        assert errors[0].long_message == ""
        assert errors[0].severity == ""

    def test_extract_errors_empty_errors(self):
        response = {}
        errors = _extract_errors(response)

        assert errors == []
