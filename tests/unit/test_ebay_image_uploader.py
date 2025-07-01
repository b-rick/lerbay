import xml.etree.ElementTree as ET
from unittest.mock import Mock

import pytest

from ebay.EbayImageUploader import EbayImageUploader
from gsheets.GSheetsImageStatusPersister import UploadStatus
from tests.fixtures.ebay_responses import (
    UPLOAD_PICTURE_ERROR_XML,
    UPLOAD_PICTURE_SUCCESS_XML,
)


class TestEbayImageUploader:
    @pytest.fixture
    def oauth_manager(self):
        oauth = Mock()
        oauth.access_token = "test_access_token"
        oauth.config.api_base_url = "https://api.ebay.com"
        return oauth

    @pytest.fixture
    def uploader(self, oauth_manager):
        return EbayImageUploader(oauth_manager)

    def test_uploader_happy_path(self, uploader, mocker):
        mocker.patch("builtins.open", mocker.mock_open(read_data=b"fake_image_data"))

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = UPLOAD_PICTURE_SUCCESS_XML
        mocker.patch("requests.post", return_value=mock_response)

        result = uploader.upload("test_folder", "test_image.png")

        assert result.status == UploadStatus.SUCCESS
        assert result.image_name == "test_image"
        assert result.image_folder == "test_folder"
        assert result.image_format == "JPEG"
        assert "ebayimg.com" in result.image_url
        assert result.use_by_date is not None
        assert result.upload_timestamp is not None

    def test_uploader_unhappy_path(self, uploader, mocker):
        mocker.patch("builtins.open", mocker.mock_open(read_data=b"fake_image_data"))

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = UPLOAD_PICTURE_ERROR_XML
        mocker.patch("requests.post", return_value=mock_response)

        with pytest.raises(Exception) as exc_info:
            uploader.upload("test_folder", "test_image.png")

        assert "Invalid image format" in str(exc_info.value)

    def test_build_headers(self, uploader):
        headers = uploader._build_headers()

        assert headers["X-EBAY-API-COMPATIBILITY-LEVEL"] == "1421"
        assert headers["X-EBAY-API-DETAIL-LEVEL"] == "0"
        assert headers["X-EBAY-API-RESPONSE-ENCODING"] == "XML"
        assert headers["X-EBAY-API-CALL-NAME"] == "UploadSiteHostedPictures"
        assert headers["X-EBAY-API-SITEID"] == "15"
        assert headers["X-EBAY-API-API-IAF-TOKEN"] == "test_access_token"

    def test_build_xml_payload(self, uploader):
        payload = uploader._build_xml_payload("test_image")

        root = ET.fromstring(payload)

        assert "eBLBaseComponents" in root.tag

        assert "test_image" in payload

    def test_build_xml_payload_with_custom_picture_set(self, uploader):
        payload = uploader._build_xml_payload("test_image", "Standard")

        assert "Standard" in payload
