from dataclasses import asdict, dataclass, fields
from datetime import UTC, datetime, timedelta
from typing import Any

import pandas as pd

from gsheets.GWorkbook import Workbook

CATEGORIES = {
    "Jeans": 11554,
    "Shorts": 11555,
    "Tops": 53159,
    "Dresses": 63861,
    "Coats/Jackets/Vests": 63862,
    "Pants": 63863,
    "Skirts": 63864,
    "Suits": 63865,
    "Jumpers": 63866,
    "Activewear - Pants": 261046,
    "Activewear - Shorts": 260955,
    "Activewear - Tops": 185082,
    "Activewear - Sports Bras": 185083,
}

CONDITIONS = {
    "New (With Tags)": 1000,
    "New (Without Tags)": 1500,
    "New (With Imperfections)": 1750,
    "Pre-Owned Excellent": 2990,
    "Pre-Owned Good": 3000,
    "Pre-Owned Fair": 3010,
}


@dataclass
class InventoryItem:
    image_folder: str
    title: str
    description: str
    buy_now_price: float
    category: str
    dress_length: str
    size: str
    colour: str
    brand: str
    style: str
    type: str
    condition: str
    department: str
    start_price: float
    reserve_price: float
    listing_duration: int
    dispatch_time_max: int
    quantity: int
    postal_code: int

    @classmethod
    def from_dict(cls, data: dict) -> InventoryItem:
        return cls(
            image_folder=data["image_folder"],
            title=data["title"],
            description=data["description"],
            buy_now_price=float(data["buy_now_price"]),
            category=data["category"],
            dress_length=data["dress_length"],
            size=data["size"],
            colour=data["colour"],
            brand=data["brand"],
            style=data["style"],
            type=data["type"],
            department=data["department"],
            condition=data["condition"],
            start_price=float(data["start_price"]),
            reserve_price=float(data.get("reserve_price", 0.0)),
            listing_duration=int(data["listing_duration"]),
            dispatch_time_max=int(data["dispatch_time_max"]),
            quantity=int(data["quantity"]),
            postal_code=int(data.get("postal_code")),
        )


    @classmethod
    def column_names(cls) -> list[str]:
        return [f.name for f in fields(cls)]

    def to_sheet_row(self) -> list:
        return list(asdict(self).values())

    def item_specifics(self) -> dict[str, Any]:
        return {
            "Department": self.department,
            "Style": self.style,
            "Brand": self.brand,
            "Size": self.size,
            "Dress Length": self.dress_length,
            "Colour": self.colour,
            "Type": self.type,
        }

    @classmethod
    def from_image_folder(cls, item_folder: str) -> InventoryItem:
        return InventoryItem(
            image_folder=item_folder,
            title="",
            description="",
            buy_now_price=0.0,
            category="",
            dress_length="",
            size="",
            colour="",
            brand="",
            style="",
            type="",
            department="",
            condition="",
            start_price=0.0,
            reserve_price=0.0,
            listing_duration=0,
            dispatch_time_max=0,
            quantity=0,
            postal_code=0,
        )

    def main_content(self) -> dict[str, Any]:
        category_id: int = CATEGORIES[self.category]
        condition_id: int = CONDITIONS[self.condition]

        schedule_time: str = (datetime.now(UTC) + timedelta(days=3)).strftime(
            "%Y-%m-%dT%H:%M:%S.000Z"
        )

        return {
            "Title": self.title,
            "Description": self.description,
            "PrimaryCategory": {"CategoryID": category_id},
            "CategoryMappingAllowed": True,
            "Country": "AU",
            "Currency": "AUD",
            "DispatchTimeMax": self.dispatch_time_max,
            "ListingDuration": f"Days_{self.listing_duration}",
            "ListingType": "Chinese",
            "PictureDetails": {},
            "PostalCode": self.postal_code,
            "Quantity": self.quantity,
            "StartPrice": float(self.start_price),
            "BuyItNowPrice": float(self.buy_now_price),
            "ReservePrice": 0.0,
            "ConditionID": condition_id,
            "ScheduleTime": schedule_time,
            "SellerProfiles": {
                "SellerPaymentProfile": {"PaymentProfileID": 316049117021},
                "SellerReturnProfile": {"ReturnProfileID": 316049115021},
                "SellerShippingProfile": {"ShippingProfileID": 321300735021},
            },
            "Site": "Australia",
        }


def _selection_to_dict(selection: pd.Series) -> InventoryItem | None:
    if selection.empty:
        return None
    row = selection.iloc[0]
    return InventoryItem.from_dict(row.to_dict())


class GSheetsListingInputReader:
    def __init__(self, workbook: Workbook):
        self.workbook = workbook

    def get_listing_input_by_title(self, title: str) -> InventoryItem | None:
        df = self.workbook.df()
        selection = df[(df["title"] == title)]
        return _selection_to_dict(selection)

    def get_listing_input_by_image_folder(self, image_folder: str) -> InventoryItem | None:
        df = self.workbook.df()
        selection = df[(df["image_folder"] == image_folder)]
        return _selection_to_dict(selection)

    def get_listing_inputs_by_titles(self, titles: list[str]) -> InventoryItem | None:
        df = self.workbook.df()
        selection = df[(df["title"].isin(titles))]
        return _selection_to_dict(selection)

    def get_listing_inputs_df(self) -> pd.DataFrame:
        return self.workbook.df()

    def folder_exists(self, image_folder: str) -> bool:
        df = self.workbook.df()
        if df.empty:
            return False
        return image_folder in df["image_folder"].values

    def stage_folder(self, image_folder: str) -> bool:
        if self.folder_exists(image_folder):
            return False

        staged_item = InventoryItem.from_image_folder(image_folder)

        self.workbook.append_row(staged_item.to_sheet_row())
        return True

    def stage_folders(self, image_folders: list[str]) -> int:
        if not image_folders:
            return 0

        df = self.workbook.df()
        if df.empty:
            existing_folders: set[str] = set()
        else:
            existing_folders = set(df["image_folder"].dropna().values)

        new_folders = [f for f in image_folders if f not in existing_folders]
        if not new_folders:
            return 0

        rows = []
        for folder in new_folders:
            staged_item = InventoryItem.from_image_folder(folder)
            rows.append(staged_item.to_sheet_row())

        self.workbook.append_rows(rows)
        return len(new_folders)

    def update_item(self, item: InventoryItem) -> bool:
        self.workbook.update_row("image_folder", item.to_sheet_row())
        return True
