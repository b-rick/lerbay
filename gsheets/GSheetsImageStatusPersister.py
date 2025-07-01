from dataclasses import dataclass, fields
from enum import Enum

import pandas as pd

from gsheets.GWorkbook import Workbook


class UploadStatus(Enum):
    SUCCESS = "Success"
    WARNING = "Warning"
    ERROR = "Failure"

    @classmethod
    def from_value(cls, value: str):
        if not isinstance(value, str):
            return cls.ERROR
        for member in cls:
            if member.value.lower() == value.lower():
                return member
        return cls.ERROR


@dataclass
class PictureUploadResult:
    status: UploadStatus
    image_name: str
    image_folder: str
    image_url: str
    image_format: str
    use_by_date: str
    upload_timestamp: str

    @classmethod
    def column_names(cls) -> list[str]:
        return [f.name for f in fields(cls)]

    @classmethod
    def from_dict(cls, data: dict) -> PictureUploadResult:
        return cls(
            status=UploadStatus.from_value(data["status"]),
            image_name=data["image_name"],
            image_folder=data["image_folder"],
            image_url=data["image_url"],
            image_format=data["image_format"],
            use_by_date=data["use_by_date"],
            upload_timestamp=data["upload_timestamp"],
        )


def _selection_to_dict(selection: pd.Series) -> PictureUploadResult | None:
    if selection.empty:
        return None
    row = selection.iloc[0]
    return PictureUploadResult.from_dict(row.to_dict())


class GSheetsImageStatusPersister:
    def __init__(self, workbook: Workbook):
        self.workbook = workbook

    def get_upload_result(
        self, image_folder: str, image_name: str
    ) -> PictureUploadResult:
        df = self.workbook.df()
        stripped_name = image_name.split(".")[0]
        selection = df[
            (df["image_name"] == stripped_name) & (df["image_folder"] == image_folder)
        ]
        return _selection_to_dict(selection)

    def get_upload_results(self, image_folder: str) -> list[PictureUploadResult]:
        df = self.workbook.df()
        selection = df[(df["image_folder"] == image_folder)]
        results = []
        for row_dict in selection.to_dict(orient="records"):
            results.append(PictureUploadResult.from_dict(row_dict))
        return results

    def persist(self, upload_result: PictureUploadResult) -> None:
        row = [
            upload_result.status.value,
            upload_result.image_name,
            upload_result.image_folder,
            upload_result.image_url,
            upload_result.image_format,
            upload_result.use_by_date,
            upload_result.upload_timestamp,
        ]
        self.workbook.append_row(row)
