from collections.abc import Sequence
from typing import Any, Protocol

import gspread
import pandas as pd
from google.oauth2 import service_account

from config import GOOGLE_SHEETS_SCOPES, GoogleConfig


class Workbook(Protocol):
    def df(self) -> pd.DataFrame: ...

    def append_row(self, rows: Sequence[str | int | float]): ...

    def append_rows(self, rows: list[Sequence[str | int | float]]): ...

    def remove_row(self, target_column: str, target_value: Any): ...

    def update_row(self, target_column: str, row: Sequence[str | int | float]): ...


class GWorkbook:
    client: gspread.Client
    sheet: gspread.Worksheet
    workbook: gspread.Spreadsheet
    expected_headers: list[str]

    def __init__(self, config: GoogleConfig, sheet_name: str, expected_headers: list[str]):
        creds = service_account.Credentials.from_service_account_file(
            config.service_account_file, scopes=GOOGLE_SHEETS_SCOPES
        )
        self.client = gspread.authorize(creds)
        self.workbook = self.client.open(config.worksheet_name)
        self.sheet = self.workbook.worksheet(sheet_name)
        self.expected_headers = expected_headers

    def df(self) -> pd.DataFrame:
        return pd.DataFrame(
            self.sheet.get_all_records(expected_headers=self.expected_headers),
            columns=self.expected_headers,
        )

    def append_row(self, rows: Sequence[str | int | float], *args, **kwargs) -> None:
        self.sheet.append_row(rows, *args, **kwargs)

    def append_rows(self, rows: list[Sequence[str | int | float]], *args, **kwargs) -> None:
        self.sheet.append_rows(rows, *args, **kwargs)

    def remove_row(self, target_column: str, target_value: Any) -> None:
        records = self.sheet.get_all_records(expected_headers=self.expected_headers)
        for idx, record in enumerate(records):
            if record.get(target_column) == target_value:
                # gspread uses 1-based indexing, row 1 is headers
                row_number = idx + 2
                self.sheet.delete_rows(row_number)
                return

    def update_row(self, target_column: str, row: Sequence[str | int | float]) -> None:
        records = self.sheet.get_all_records(expected_headers=self.expected_headers)
        if not records:
            return

        column_order = list(records[0].keys())
        col_idx = column_order.index(target_column)
        target_value = row[col_idx]

        for idx, record in enumerate(records):
            if record.get(target_column) == target_value:
                row_number = idx + 2
                self.sheet.delete_rows(row_number)
                self.append_row(row)
                return
