from dataclasses import dataclass, fields
from datetime import UTC, datetime
from enum import Enum
from typing import Any

import pandas as pd

from gsheets.GWorkbook import Workbook


class ListingStatus(Enum):
    INACTIVE = "inactive"
    ACTIVE = "active"
    SCHEDULED = "scheduled"

    @classmethod
    def from_value(cls, value: str):
        if not isinstance(value, str):
            return cls.INACTIVE
        for member in cls:
            if member.value.lower() == value.lower():
                return member
        return cls.INACTIVE


@dataclass
class Listing:
    title: str
    listing_status: ListingStatus
    item_id: int
    item_url: str
    start_time: str

    @classmethod
    def from_dict(cls, data: dict) -> Listing:
        return cls(
            title=data["title"],
            listing_status=ListingStatus.from_value(data["listing_status"]),
            item_id=int(data["item_id"]),
            item_url=data["item_url"],
            start_time=data["start_time"],
        )

    @classmethod
    def column_names(cls) -> list[str]:
        return [f.name for f in fields(cls)]

    @classmethod
    def from_get_item_response(cls, response: dict[str, Any]) -> Listing:
        item = response["GetItemResponse"]["Item"]

        item_id = item["ItemID"]
        title = item["Title"]

        selling_status = item.get("SellingStatus", {}).get("ListingStatus")
        start_time_raw = item.get("ListingDetails", {}).get("StartTime")

        now = datetime.now(UTC)

        status = ListingStatus.INACTIVE

        if selling_status == "Active" and start_time_raw:
            start_time = datetime.fromisoformat(start_time_raw.replace("Z", "+00:00"))

            if start_time > now:
                status = ListingStatus.SCHEDULED
            else:
                status = ListingStatus.ACTIVE

        return cls(
            item_id=item_id,
            item_url=f"https://www.ebay.com.au/itm/{item_id}",
            title=title,
            listing_status=status,
            start_time=start_time_raw,
        )


def _selection_to_dict(selection: pd.Series) -> Listing | None:
    if selection.empty:
        return None
    row = selection.iloc[0]
    return Listing.from_dict(row.to_dict())


class GSheetsListingPersister:
    def __init__(self, workbook: Workbook):
        self.workbook = workbook

    def get_listing_by_title(self, title: str) -> Listing | None:
        df = self.workbook.df()
        selection = df[(df["title"] == title)]
        return _selection_to_dict(selection)

    def get_listing_by_item_id(self, item_id: int) -> Listing | None:
        df = self.workbook.df()
        selection = df[(df["item_id"] == item_id)]
        return _selection_to_dict(selection)

    def get_listings(self) -> list[Listing]:
        df = self.workbook.df()
        results = []
        for row_dict in df.to_dict(orient="records"):
            results.append(Listing.from_dict(row_dict))
        return results

    def get_listings_df(self) -> pd.DataFrame:
        return self.workbook.df()

    def persist(self, listing_result: Listing) -> None:
        row = [
            listing_result.title,
            listing_result.listing_status.value,
            listing_result.item_id,
            listing_result.item_url,
            listing_result.start_time,
        ]
        self.workbook.append_row(row)

    def remove(self, item_id: int) -> None:
        self.workbook.remove_row("item_id", item_id)

    def update(self, listing: Listing) -> None:
        row = [
            listing.title,
            listing.listing_status.value,
            listing.item_id,
            listing.item_url,
            listing.start_time,
        ]
        self.workbook.update_row("title", row)
