"""Shared pytest fixtures for all tests."""

import json
from collections.abc import Sequence
from typing import Any
from unittest.mock import Mock

import pandas as pd
import pytest

from config import EbayConfig, GoogleConfig
from ebay.EbayImageUploader import EbayImageUploader
from ebay.EbayOAuthManager import EbayOAuthManager
from gsheets.GSheetsImageStatusPersister import GSheetsImageStatusPersister
from tests.fixtures.ebay_responses import UPLOAD_PICTURE_SUCCESS_XML
from tests.fixtures.gsheets_data import image_upload_data


class InMemoryGWorkbook:
    dataframe: pd.DataFrame
    expected_headers: list[str]

    def __init__(self, dataframe: pd.DataFrame, expected_headers: list[str] | None = None) -> None:
        self.dataframe = dataframe
        self.expected_headers = expected_headers or list(dataframe.columns)

    def df(self) -> pd.DataFrame:
        return self.dataframe[self.expected_headers].copy()

    def append_row(self, rows: Sequence[str | int | float]) -> None:
        new_row = pd.DataFrame([rows], columns=self.dataframe.columns)
        self.dataframe = pd.concat([self.dataframe, new_row], ignore_index=True)

    def append_rows(self, rows: list[Sequence[str | int | float]]) -> None:
        if rows:
            new_rows = pd.DataFrame(rows, columns=self.dataframe.columns)
            self.dataframe = pd.concat([self.dataframe, new_rows], ignore_index=True)

    def remove_row(self, target_column: str, target_value: Any) -> None:
        mask = self.dataframe[target_column] == target_value
        matching_indices = self.dataframe[mask].index
        if len(matching_indices) > 0:
            self.dataframe = self.dataframe.drop(matching_indices[0])
            self.dataframe = self.dataframe.reset_index(drop=True)

    def update_row(self, target_column: str, row: Sequence[str | int | float]) -> None:
        col_idx = self.dataframe.columns.get_loc(target_column)
        target_value = row[col_idx]

        mask = self.dataframe[target_column] == target_value
        matching_indices = self.dataframe[mask].index
        if len(matching_indices) > 0:
            self.dataframe = self.dataframe.drop(matching_indices[0])
            self.dataframe = self.dataframe.reset_index(drop=True)
            self.append_row(row)


@pytest.fixture
def mock_ebay_oauth_manager():
    mock = Mock()
    mock.access_token = "test_access_token_12345"
    mock.refresh_token = "test_refresh_token_67890"
    mock.config = Mock()
    mock.config.api_base_url = "https://api.ebay.com"
    mock.config.client_id = "test_client_id"
    mock.config.client_secret = "test_client_secret"
    mock.config.auth_base_url = "https://auth.ebay.com"
    mock.config.redirect_uri = "https://example.com/callback"
    mock.is_authorized = Mock(return_value=True)
    mock.get_valid_access_token = Mock(return_value="test_access_token_12345")
    return mock


@pytest.fixture
def mock_requests_post(mocker):
    return mocker.patch("requests.post")


@pytest.fixture
def mock_requests_get(mocker):
    return mocker.patch("requests.get")


@pytest.fixture
def mock_requests_request(mocker):
    return mocker.patch("requests.request")


@pytest.fixture
def mock_file_operations(mocker):
    mocker.patch("builtins.open", mocker.mock_open())
    mocker.patch("os.path.exists", return_value=True)
    mocker.patch("json.dump")
    mocker.patch("json.load", return_value={})


@pytest.fixture
def mock_datetime(mocker):
    mock_dt = mocker.patch("datetime.datetime")
    mock_dt.now.return_value = mocker.Mock(isoformat=lambda: "2025-01-01T00:00:00")
    return mock_dt


@pytest.fixture
def ebay_config(tmp_path):
    token_file = tmp_path / "ebay_tokens.json"
    return EbayConfig(
        client_id="test_client_id",
        client_secret="test_client_secret",
        redirect_uri="http://localhost:8080",
        dev_id="test_dev_id",
        sandbox=True,
        token_file_sandbox=str(token_file),
    )


@pytest.fixture
def google_config(tmp_path):
    service_account_file = tmp_path / "service_account.json"
    service_account_file.write_text(json.dumps({"type": "service_account"}))
    return GoogleConfig(
        service_account_file=str(service_account_file), drive_mount="/mnt/gdrive"
    )


@pytest.fixture
def ebay_oauth_manager(ebay_config):
    oauth_manager = EbayOAuthManager(ebay_config)
    oauth_manager.access_token = "test_access_token"
    return oauth_manager


@pytest.fixture
def mock_gworkbook_with_image_columns():
    return InMemoryGWorkbook(pd.DataFrame(columns=["image_name", "image_folder"]))


@pytest.fixture
def picture_uploader_with_success_response(ebay_oauth_manager, mocker):
    uploader = EbayImageUploader(ebay_oauth_manager)
    mock_response = Mock()
    mock_response.text = UPLOAD_PICTURE_SUCCESS_XML
    mocker.patch("requests.post", return_value=mock_response)
    return uploader


@pytest.fixture
def picture_persister_with_empty_results(mock_gworkbook_with_image_columns):
    return GSheetsImageStatusPersister(mock_gworkbook_with_image_columns)


@pytest.fixture
def picture_persister_with_results():
    return create_persister_with_results("Item1")


def create_persister_with_results(tmp_folder: str) -> GSheetsImageStatusPersister:
    df = pd.DataFrame(image_upload_data(str(tmp_folder)))
    gworkbook = InMemoryGWorkbook(df)
    return GSheetsImageStatusPersister(gworkbook)
