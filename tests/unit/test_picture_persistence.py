import pytest

from gsheets.GSheetsImageStatusPersister import (
    GSheetsImageStatusPersister,
    PictureUploadResult,
    UploadStatus,
)
from tests.conftest import InMemoryGWorkbook
from tests.fixtures.gsheets_data import IMAGE_UPLOAD_DF


class TestUploadStatus:
    def test_upload_status_from_value_happy_path(self):
        assert UploadStatus.from_value("Success") == UploadStatus.SUCCESS
        assert UploadStatus.from_value("success") == UploadStatus.SUCCESS
        assert UploadStatus.from_value("Warning") == UploadStatus.WARNING
        assert UploadStatus.from_value("warning") == UploadStatus.WARNING
        assert UploadStatus.from_value("Failure") == UploadStatus.ERROR
        assert UploadStatus.from_value("failure") == UploadStatus.ERROR
        assert UploadStatus.from_value("unknown") == UploadStatus.ERROR


class TestPictureUploadResult:
    def test_picture_upload_result_from_dict_happy_path(self):
        data = {
            "status": "Success",
            "image_name": "test_image",
            "image_folder": "Item1",
            "image_url": "https://i.ebayimg.com/test.jpg",
            "image_format": "JPEG",
            "use_by_date": "2025-12-31T23:59:59Z",
            "upload_timestamp": "2025-01-01T12:00:00Z",
        }

        result = PictureUploadResult.from_dict(data)

        assert result.status == UploadStatus.SUCCESS
        assert result.image_name == "test_image"
        assert result.image_folder == "Item1"
        assert result.image_url == "https://i.ebayimg.com/test.jpg"
        assert result.image_format == "JPEG"


class TestGSheetsImageStatusPersister:
    @pytest.fixture
    def workbook(self):
        return InMemoryGWorkbook(IMAGE_UPLOAD_DF.copy())

    @pytest.fixture
    def persister(self, workbook):
        return GSheetsImageStatusPersister(workbook)

    def test_get_upload_result(self, persister):
        result = persister.get_upload_result("Item1", "image1.jpg")

        assert result is not None
        assert result.image_name == "image1"
        assert result.image_folder == "Item1"
        assert result.status == UploadStatus.SUCCESS
        assert "ebayimg.com" in result.image_url

    def test_get_upload_result_missing_image(self, persister):
        result = persister.get_upload_result("Item1", "non_existent.jpg")

        assert result is None

    def test_get_upload_results(self, persister):
        results = persister.get_upload_results("Item1")

        assert len(results) == 2
        assert all(r.image_folder == "Item1" for r in results)
        assert results[0].image_name == "image1"
        assert results[1].image_name == "image2"

    def test_get_upload_results_missing(self, persister):
        results = persister.get_upload_results("NonExistentFolder")

        assert results == []

    def test_persist_upload_result(self, persister, workbook):
        result = PictureUploadResult(
            status=UploadStatus.SUCCESS,
            image_name="test_image",
            image_folder="Item1",
            image_url="https://i.ebayimg.com/test.jpg",
            image_format="JPEG",
            use_by_date="2025-12-31T23:59:59Z",
            upload_timestamp="2025-01-01T12:00:00Z",
        )

        persister.persist(result)

        df = workbook.df()
        assert len(df) == 4
        new_row = df.iloc[-1]
        assert new_row["status"] == "Success"
        assert new_row["image_name"] == "test_image"
        assert new_row["image_folder"] == "Item1"
