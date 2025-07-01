import builtins
import logging
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Any

import requests
import xmltodict
from dicttoxml import dicttoxml

from ebay.EbayOAuthManager import EbayOAuthManager
from gsheets.GSheetsImageStatusPersister import PictureUploadResult
from gsheets.GSheetsListingPersister import Listing

logger = logging.getLogger(__name__)


@dataclass
class EbayError:
    error_code: str
    short_message: str
    long_message: str
    severity: str


@dataclass
class AddItemResult:
    success: bool
    item_id: int | None = None
    errors: list[EbayError] | None = None

    def get_error_messages(self) -> list[str]:
        if not self.errors:
            return []
        return [e.long_message for e in self.errors if e.severity == "Error"]


def _extract_errors(response: dict) -> list[EbayError]:
    logger.debug(f"_extract_errors received: {type(response)} = {response}")
    errors_container = response.get("Errors", {})
    logger.debug(f"errors_container: {type(errors_container)} = {errors_container}")
    if not errors_container:
        return []

    if isinstance(errors_container, list):
        logger.debug("errors_container is a list, using directly")
        errors_raw = errors_container
    else:
        errors_raw = errors_container.get("Error", [])
        logger.debug(f"errors_raw from Error key: {type(errors_raw)} = {errors_raw}")

    if isinstance(errors_raw, dict):
        errors_raw = [errors_raw]

    errors = []
    for err in errors_raw:
        logger.debug(f"Processing error: {type(err)} = {err}")
        if isinstance(err, dict):
            errors.append(
                EbayError(
                    error_code=err.get("ErrorCode", ""),
                    short_message=err.get("ShortMessage", ""),
                    long_message=err.get("LongMessage", ""),
                    severity=err.get("SeverityCode", ""),
                )
            )
        else:
            logger.warning(f"Unexpected error type: {type(err)} = {err}")
    return errors


def _parse_add_item_response(response: dict) -> AddItemResult:
    logger.debug(f"_parse_add_item_response received: {response}")
    add_item_response = response.get("AddItemResponse", {})
    ack = add_item_response.get("Ack", "")

    if ack == "Success":
        item_id = add_item_response.get("ItemID")
        return AddItemResult(success=True, item_id=int(item_id))

    if ack == "Warning":
        item_id = add_item_response.get("ItemID")
        errors = _extract_errors(add_item_response)
        return AddItemResult(success=True, item_id=int(item_id), errors=errors)

    errors = _extract_errors(add_item_response)
    return AddItemResult(success=False, errors=errors)


class EbayListingManager:
    def __init__(self, oauth_manager: EbayOAuthManager):
        self.oauth_manager = oauth_manager
        self.endpoint = f"{oauth_manager.config.api_base_url}/ws/api.dll"

    def _build_headers(self, call_name: str):
        return {
            "X-EBAY-API-SITEID": "15",
            "X-EBAY-API-COMPATIBILITY-LEVEL": "1421",
            "X-EBAY-API-CALL-NAME": call_name,
            "X-EBAY-API-IAF-TOKEN": self.oauth_manager.access_token,
            "X-EBAY-API-APP-NAME": self.oauth_manager.config.client_id,
            "X-EBAY-API-DEV-NAME": self.oauth_manager.config.dev_id,
            "X-EBAY-API-CERT-NAME": self.oauth_manager.config.client_secret,
        }

    @staticmethod
    def build_item_specifics(data):
        item_specifics_el = ET.Element("ItemSpecifics")

        if isinstance(data, dict):
            data = [{"Name": k, "Value": v} for k, v in data.items()]

        for pair in data:
            nv_list = ET.SubElement(item_specifics_el, "NameValueList")
            name_el = ET.SubElement(nv_list, "Name")
            name_el.text = str(pair["Name"])
            value_el = ET.SubElement(nv_list, "Value")
            value_el.text = str(pair["Value"])

        return item_specifics_el

    @staticmethod
    def _add_pictures(
        xml_root: ET.Element, images: post_listing[PictureUploadResult]
    ) -> ET.Element:
        picture_details = xml_root.find(".//PictureDetails")

        gallery = ET.SubElement(picture_details, "GalleryType")
        gallery.text = "Plus"

        for image in images:
            pic = ET.SubElement(picture_details, "PictureURL")
            pic.text = image.image_url

        return picture_details

    def _build_xml_post_payload(
        self,
        content: dict[str, str],
        item_specifics: dict[str, Any],
        images: builtins.list[PictureUploadResult],
    ) -> str:
        xml_content = dicttoxml(content, custom_root="Item", attr_type=False)
        root = ET.fromstring(xml_content)
        self._add_pictures(root, images)
        xml_item_specifics = self.build_item_specifics(item_specifics)
        root.append(xml_item_specifics)

        return f"""<?xml version="1.0" encoding="utf-8"?>
        <AddItemRequest xmlns="urn:ebay:apis:eBLBaseComponents">
            <ErrorLanguage>en_AU</ErrorLanguage>
            <WarningLevel>High</WarningLevel>
            {ET.tostring(root, encoding="unicode")}
        </AddItemRequest>"""

    @staticmethod
    def _build_xml_get_payload(item_id: int) -> str:
        return f"""<?xml version="1.0" encoding="utf-8"?>
        <GetItemRequest xmlns="urn:ebay:apis:eBLBaseComponents">
            <ErrorLanguage>en_AU</ErrorLanguage>
            <WarningLevel>High</WarningLevel>
            <ItemID>{item_id}</ItemID>
        </GetItemRequest>"""

    def _post(self, method_name: str, data: str):
        headers = self._build_headers(method_name)

        response = requests.post(self.endpoint, headers=headers, data=data)

        if response.status_code != 200:
            raise Exception(f"HTTP Error {response.status_code}: {response.text}")

        raw_xml = response.text
        parsed_xml = xmltodict.parse(raw_xml)
        return parsed_xml

    def post_listing(
        self,
        content: dict[str, str],
        item_specifics: dict[str, Any],
        images: builtins.list[PictureUploadResult],
    ) -> AddItemResult:
        xml_payload = self._build_xml_post_payload(content, item_specifics, images)
        result = self._post("AddItem", xml_payload)
        return _parse_add_item_response(result)

    def get_listing_status(self, item_id: int) -> Listing | None:
        """
        Gets an item listing on ebay
        """
        xml_payload = self._build_xml_get_payload(item_id)
        result = self._post("GetItem", xml_payload)
        try:
            return Listing.from_get_item_response(result)
        except (TypeError, KeyError):
            return None


if __name__ == "__main__":
    from config import AppConfig
    from gsheets.GSheetsImageStatusPersister import GSheetsImageStatusPersister
    from gsheets.GWorkbook import GWorkbook

    item_specifics = {
        "Department": "Foo",
        "Style": "Bar",
        "Brand": "Brand",
        "Size": "M",
        "Dress Length": "Long",
        "Colour": "Red",
    }

    content = {
        "Title": "Frog man 5!",
        "Description": "A really cool frog man thingo thingo 3",
        "PrimaryCategory": {"CategoryID": 63861},
        "CategoryMappingAllowed": True,
        "Country": "AU",
        "Currency": "AUD",
        "DispatchTimeMax": 3,
        "ListingDuration": "Days_10",
        "ListingType": "Chinese",
        "PictureDetails": {},
        "PostalCode": 2000,
        "Quantity": 1,
        "StartPrice": 1.0,
        "BuyItNowPrice": 50.0,
        "ReservePrice": 0.0,
        "ConditionID": 1000,
        "ScheduleTime": "2025-12-31T19:00:00.000Z",
        "SellerProfiles": {
            "SellerPaymentProfile": {"PaymentProfileID": 316049117021},
            "SellerReturnProfile": {"ReturnProfileID": 316049115021},
            "SellerShippingProfile": {"ShippingProfileID": 321300735021},
        },
        "Site": "Australia",
    }

    config = AppConfig()
    oauth_manager = EbayOAuthManager(config.ebay)
    oauth_manager.init()
    listing_manager = EbayListingManager(oauth_manager)

    def gdrive_path(path: str) -> str:
        return f"{config.google.drive_mount}{path}"

    pictures_workbook = GWorkbook(config.google, config.google.images_sheet, PictureUploadResult.column_names())
    picture_persister = GSheetsImageStatusPersister(pictures_workbook)
    images = picture_persister.get_upload_results(gdrive_path("Item1"))

    item_id = listing_manager.post_listing(content, item_specifics, images)
    logger.info(f"Posted listing with item_id: {item_id}")
