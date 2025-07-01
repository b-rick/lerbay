import logging
import xml.etree.ElementTree as ET

import requests
import xmltodict

from ebay.EbayOAuthManager import EbayOAuthManager
from gsheets.GSheetsImageStatusPersister import PictureUploadResult, UploadStatus

logger = logging.getLogger(__name__)


class EbayImageUploader:
    def __init__(self, oauth: EbayOAuthManager):
        self.oauth = oauth
        self.endpoint = f"{oauth.config.api_base_url}/ws/api.dll"

    def _build_headers(self):
        return {
            "X-EBAY-API-COMPATIBILITY-LEVEL": "1421",
            "X-EBAY-API-DETAIL-LEVEL": "0",
            "X-EBAY-API-RESPONSE-ENCODING": "XML",
            "X-EBAY-API-API-IAF-TOKEN": self.oauth.access_token,
            "X-EBAY-API-CALL-NAME": "UploadSiteHostedPictures",
            "X-EBAY-API-SITEID": "15",
        }

    def _build_xml_payload(
        self, picture_name: str, picture_set: str = "Supersize"
    ) -> str:
        return (
            """<?xml version="1.0" encoding="utf-8"?>
<UploadSiteHostedPicturesRequest xmlns="urn:ebay:apis:eBLBaseComponents">
  <RequesterCredentials>
   <ebl:eBayAuthToken xmlns:ebl="urn:ebay:apis:eBLBaseComponents">"""
            + f"""{self.oauth.access_token}</ebl:eBayAuthToken>
  </RequesterCredentials>
  <PictureSet>{picture_set}</PictureSet>
  <PictureName>{picture_name}</PictureName>
</UploadSiteHostedPicturesRequest>"""
        )

    def upload(self, image_folder: str, local_image_path: str) -> PictureUploadResult:
        """
        Uploads an image to eBay Picture Services.
        Returns a dict with the result and FullURL if successful.
        """
        full_path = f"{image_folder}/{local_image_path}"
        image_name = local_image_path.split(".")[0]
        xml_payload = self._build_xml_payload(image_name)
        headers = self._build_headers()

        with open(full_path, "rb") as image_file:
            files = {
                "XML Payload": (None, xml_payload, "text/xml"),
                "dummy": (image_name, image_file, "image/png"),
            }

            response = requests.post(self.endpoint, headers=headers, files=files)
        response.raise_for_status()
        # Parse XML response
        tree = ET.fromstring(response.text)
        ns = {"ebay": "urn:ebay:apis:eBLBaseComponents"}

        ack = tree.findtext("ebay:Ack", namespaces=ns)
        upload_status = UploadStatus.from_value(ack)
        if ack not in ("Success", "Warning"):
            errors = [
                err.text for err in tree.findall(".//ebay:LongMessage", namespaces=ns)
            ]
            logger.error(f"Upload errors: {errors}")
            raise Exception(errors)

        raw_xml = response.text
        parsed_xml = xmltodict.parse(raw_xml)
        image_response = parsed_xml["UploadSiteHostedPicturesResponse"]
        image_details = image_response["SiteHostedPictureDetails"]
        return PictureUploadResult(
            status=upload_status,
            image_name=image_name,
            image_folder=image_folder,
            image_format=image_details["PictureFormat"],
            image_url=image_details["FullURL"],
            use_by_date=image_details["UseByDate"],
            upload_timestamp=image_response["Timestamp"],
        )
