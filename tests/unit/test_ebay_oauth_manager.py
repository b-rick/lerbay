import json
from datetime import datetime, timedelta
from unittest.mock import Mock, mock_open

import pytest

from config import EbayConfig
from ebay.EbayOAuthManager import EbayOAuthManager
from tests.fixtures.ebay_responses import OAUTH_REFRESH_RESPONSE, OAUTH_TOKEN_RESPONSE
from tests.fixtures.test_data import SAMPLE_STORED_TOKENS, TEST_EBAY_CONFIG


class TestEbayOAuthManager:
    @pytest.fixture
    def ebay_config(self):
        return EbayConfig(**TEST_EBAY_CONFIG)

    @pytest.fixture
    def oauth_manager(self, ebay_config):
        return EbayOAuthManager(ebay_config)

    def test_oauth_happy_path(self, oauth_manager, mocker):
        mocker.patch("os.path.exists", return_value=False)
        mock_file = mocker.patch("builtins.open", mock_open())
        mocker.patch("json.dump")

        exchange_response = Mock()
        exchange_response.status_code = 200
        exchange_response.json.return_value = OAUTH_TOKEN_RESPONSE

        refresh_response = Mock()
        refresh_response.status_code = 200
        refresh_response.json.return_value = OAUTH_REFRESH_RESPONSE

        mocker.patch("requests.post", side_effect=[exchange_response, refresh_response])

        oauth_manager.init(authorization_code="test_auth_code")

        assert oauth_manager.access_token == OAUTH_REFRESH_RESPONSE["access_token"]
        assert oauth_manager.refresh_token == OAUTH_TOKEN_RESPONSE["refresh_token"]

        assert mock_file.called

    def test_oauth_unhappy_path(self, oauth_manager, mocker):
        mocker.patch("os.path.exists", return_value=False)
        mocker.patch("builtins.open", mock_open())

        error_response = Mock()
        error_response.status_code = 400
        error_response.text = "Invalid code"
        mocker.patch("requests.post", return_value=error_response)

        result = oauth_manager.exchange_code_for_tokens("bad_code")

        assert result is False
        assert oauth_manager.access_token is None
        assert oauth_manager.refresh_token is None

    def test_load_tokens_from_file_happy_path(self, oauth_manager, mocker):
        mock_file_data = json.dumps(SAMPLE_STORED_TOKENS)
        mocker.patch("os.path.exists", return_value=True)
        mocker.patch("builtins.open", mock_open(read_data=mock_file_data))

        result = oauth_manager.load_tokens_from_file()

        assert result is True
        assert oauth_manager.access_token == SAMPLE_STORED_TOKENS["access_token"]
        assert oauth_manager.refresh_token == SAMPLE_STORED_TOKENS["refresh_token"]

    def test_load_tokens_from_file_unhappy_path(self, oauth_manager, mocker):
        mocker.patch("os.path.exists", return_value=False)

        result = oauth_manager.load_tokens_from_file()

        assert result is False
        assert oauth_manager.access_token is None
        assert oauth_manager.refresh_token is None

    def test_refresh_access_token_happy_path(self, oauth_manager, mocker):
        oauth_manager.refresh_token = "test_refresh_token"
        oauth_manager.refresh_expires_at = datetime.now() + timedelta(days=100)

        mock_file = mocker.patch("builtins.open", mock_open())
        mocker.patch("json.dump")

        refresh_response = Mock()
        refresh_response.status_code = 200
        refresh_response.json.return_value = OAUTH_REFRESH_RESPONSE
        mocker.patch("requests.post", return_value=refresh_response)

        oauth_manager.refresh_access_token()

        assert oauth_manager.access_token == OAUTH_REFRESH_RESPONSE["access_token"]
        assert mock_file.called

    def test_refresh_access_token_unhappy_path(self, oauth_manager, mocker):
        mocker.patch("builtins.open", mock_open())

        oauth_manager.refresh_token = None
        oauth_manager.refresh_access_token()
        assert oauth_manager.access_token is None

        oauth_manager.refresh_token = "test_token"
        oauth_manager.refresh_expires_at = datetime.now() - timedelta(days=1)
        oauth_manager.refresh_access_token()
        assert oauth_manager.access_token is None

    def test_is_authorized_happy_path(self, oauth_manager):
        oauth_manager.access_token = "test_access_token"
        oauth_manager.refresh_token = "test_refresh_token"
        oauth_manager.refresh_expires_at = datetime.now() + timedelta(days=100)

        assert oauth_manager.is_authorized() is True

    def test_is_authorized_unhappy_path(self, oauth_manager):
        oauth_manager.access_token = None
        oauth_manager.refresh_token = "test_token"
        oauth_manager.refresh_expires_at = datetime.now() + timedelta(days=100)
        assert oauth_manager.is_authorized() is False

        oauth_manager.access_token = "test_token"
        oauth_manager.refresh_token = None
        assert oauth_manager.is_authorized() is False

        oauth_manager.access_token = "test_token"
        oauth_manager.refresh_token = "test_token"
        oauth_manager.refresh_expires_at = datetime.now() - timedelta(days=1)
        assert oauth_manager.is_authorized() is False

    def test_get_auth_url(self, oauth_manager):
        scopes = ["https://api.ebay.com/oauth/api_scope"]

        auth_url = oauth_manager.get_auth_url(scopes)

        assert "client_id=" in auth_url
        assert oauth_manager.config.client_id in auth_url
        assert "redirect_uri=" in auth_url
        assert "response_type=code" in auth_url
        assert "scope=" in auth_url

    def test_get_valid_access_token(self, oauth_manager, mocker):
        oauth_manager.refresh_token = "test_refresh_token"
        oauth_manager.refresh_expires_at = datetime.now() + timedelta(days=100)

        refresh_response = Mock()
        refresh_response.status_code = 200
        refresh_response.json.return_value = OAUTH_REFRESH_RESPONSE
        mocker.patch("requests.post", return_value=refresh_response)
        mocker.patch("builtins.open", mock_open())
        mocker.patch("json.dump")

        token = oauth_manager.get_valid_access_token()

        assert token == OAUTH_REFRESH_RESPONSE["access_token"]
