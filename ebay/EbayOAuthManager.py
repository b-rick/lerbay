import base64
import json
import logging
import os
import time
import urllib.parse
from datetime import datetime, timedelta

import requests

from config import EBAY_OAUTH_SCOPES, EbayConfig

logger = logging.getLogger(__name__)


class EbayOAuthManager:
    def __init__(self, config: EbayConfig):
        self.config = config

        self.access_token = None
        self.refresh_token = None
        self.token_expires_at = None
        self.refresh_expires_at = None

    def init(
        self, scopes: list[str] | None = None, authorization_code: str | None = None
    ):
        if scopes is None:
            scopes = EBAY_OAUTH_SCOPES
        if not self.load_tokens_from_file() or not self.is_authorized():
            if authorization_code is None:
                authorization_code = self._get_authorization_code_interactive(scopes)

            if self.exchange_code_for_tokens(authorization_code):
                logger.info("Authorization successful!")
            else:
                logger.error("Authorization failed!")

        self.refresh_access_token()

    def _get_authorization_code_interactive(self, scopes: list[str]) -> str:
        logger.info("Need to authorize. Visit this URL:")
        auth_url = self.get_auth_url(scopes)
        logger.info(auth_url)
        time.sleep(10)
        return_url = input(
            f"VISIT THIS, AUTHORIZE, PASTE URL:\n{auth_url}",
        )
        parsed_url = urllib.parse.urlparse(return_url)
        query_params = urllib.parse.parse_qs(parsed_url.query)
        return query_params.get("code", [])[0]

    def get_auth_url(self, scopes):
        auth_url = (
            f"{self.config.auth_base_url}/oauth2/authorize?"
            + urllib.parse.urlencode(
                {
                    "client_id": self.config.client_id,
                    "redirect_uri": self.config.redirect_uri,
                    "response_type": "code",
                    "scope": " ".join(scopes),
                }
            )
        )
        return auth_url

    def exchange_code_for_tokens(self, authorization_code):
        auth = base64.b64encode(
            f"{self.config.client_id}:{self.config.client_secret}".encode()
        ).decode()

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {auth}",
        }

        data = {
            "grant_type": "authorization_code",
            "code": authorization_code,
            "redirect_uri": self.config.redirect_uri,
        }

        response = requests.post(
            f"{self.config.api_base_url}/identity/v1/oauth2/token",
            headers=headers,
            data=data,
        )

        if response.status_code == 200:
            tokens = response.json()
            self._store_tokens(tokens)
            return True
        else:
            logger.error(
                f"Error exchanging code: {response.status_code} - {response.text}"
            )
            return False

    def refresh_access_token(self):
        if not self.refresh_token:
            logger.warning("No refresh token available")
            return

        if self.refresh_expires_at and datetime.now() >= self.refresh_expires_at:
            logger.warning("Refresh token has expired. Need to re-authorize.")
            return

        auth = base64.b64encode(
            f"{self.config.client_id}:{self.config.client_secret}".encode()
        ).decode()

        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {auth}",
        }

        data = {"grant_type": "refresh_token", "refresh_token": self.refresh_token}

        response = requests.post(
            f"{self.config.api_base_url}/identity/v1/oauth2/token",
            headers=headers,
            data=data,
        )
        response.raise_for_status()

        tokens = response.json()
        self._store_tokens(tokens)
        logger.info("Access token refreshed successfully")

    def _store_tokens(self, tokens):
        self.access_token = tokens["access_token"]

        expires_in = tokens.get("expires_in", 7200)  # Default 2 hours
        self.token_expires_at = datetime.now() + timedelta(seconds=expires_in)

        if "refresh_token" in tokens:
            self.refresh_token = tokens["refresh_token"]
            self.refresh_expires_at = datetime.now() + timedelta(days=547)

        self.save_tokens_to_file()

        logger.info(f"Access token valid until: {self.token_expires_at}")
        if "refresh_token" in tokens:
            logger.info(f"Refresh token valid until: {self.refresh_expires_at}")

    def save_tokens_to_file(self):
        token_data = {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "token_expires_at": (
                self.token_expires_at.isoformat() if self.token_expires_at else None
            ),
            "refresh_expires_at": (
                self.refresh_expires_at.isoformat() if self.refresh_expires_at else None
            ),
        }

        with open(self.config.token_file, "w") as f:
            json.dump(token_data, f, indent=2)

    def load_tokens_from_file(self):
        if os.path.exists(self.config.token_file):
            with open(self.config.token_file) as f:
                token_data = json.load(f)

            self.access_token = token_data.get("access_token")
            self.refresh_token = token_data.get("refresh_token")

            if token_data.get("token_expires_at"):
                self.token_expires_at = datetime.fromisoformat(
                    token_data["token_expires_at"]
                )

            if token_data.get("refresh_expires_at"):
                self.refresh_expires_at = datetime.fromisoformat(
                    token_data["refresh_expires_at"]
                )

            logger.info("Tokens loaded from file")
            return True
        else:
            return False

    def get_valid_access_token(self):
        self.refresh_access_token()
        return self.access_token

    def is_authorized(self):
        return (
            self.access_token is not None
            and self.refresh_token is not None
            and (
                not self.refresh_expires_at or datetime.now() < self.refresh_expires_at
            )
        )
