import json

import requests

from ebay.EbayOAuthManager import EbayOAuthManager


class EbayTaxonomyManager:
    def __init__(self, oauth_manager: EbayOAuthManager):
        self.oauth_manager = oauth_manager
        self.base_url = f"{oauth_manager.config.api_base_url}/commerce/taxonomy/v1"

    def _get_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.oauth_manager.access_token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
        }

    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: dict | None = None,
        params: dict | None = None,
    ) -> dict:
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()

        response = requests.request(
            method=method, url=url, headers=headers, json=data, params=params
        )

        response.raise_for_status()

        try:
            return response.json()
        except json.JSONDecodeError:
            return {}

    def get_default_category_tree_id(self, marketplace_id: str) -> dict:
        params = {"marketplace_id": marketplace_id}
        return self._make_request("GET", "/get_default_category_tree_id", params=params)

    def get_category_tree(self, category_tree_id: str) -> dict:
        endpoint = f"/category_tree/{category_tree_id}"
        return self._make_request("GET", endpoint)

    def get_category_subtree(self, category_tree_id: str, category_id: str) -> dict:
        endpoint = f"/category_tree/{category_tree_id}/get_category_subtree"
        params = {"category_id": category_id}
        return self._make_request("GET", endpoint, params=params)

    def get_category_suggestions(self, category_tree_id: str, q: str) -> dict:
        endpoint = f"/category_tree/{category_tree_id}/get_category_suggestions"
        params = {"q": q}
        return self._make_request("GET", endpoint, params=params)

    def get_item_aspects_for_category(
        self, category_tree_id: str, category_id: str
    ) -> dict:
        endpoint = f"/category_tree/{category_tree_id}/get_item_aspects_for_category"
        params = {"category_id": category_id}
        return self._make_request("GET", endpoint, params=params)

    def get_compatibility_properties(
        self, category_tree_id: str, category_id: str
    ) -> dict:
        endpoint = f"/category_tree/{category_tree_id}/get_compatibility_properties"
        params = {"category_id": category_id}
        return self._make_request("GET", endpoint, params=params)

    def get_compatibility_property_values(
        self,
        category_tree_id: str,
        compatibility_property: str,
        category_id: str,
        filter_param: str | None = None,
    ) -> dict:
        endpoint = (
            f"/category_tree/{category_tree_id}/get_compatibility_property_values"
        )
        params = {
            "compatibility_property": compatibility_property,
            "category_id": category_id,
        }
        if filter_param is not None:
            params["filter"] = filter_param
        return self._make_request("GET", endpoint, params=params)
