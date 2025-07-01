from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

EBAY_OAUTH_SCOPES = [
    "https://api.ebay.com/oauth/api_scope",
    "https://api.ebay.com/oauth/api_scope/sell.inventory",
    "https://api.ebay.com/oauth/api_scope/sell.account",
    "https://api.ebay.com/oauth/api_scope/sell.fulfillment",
    "https://api.ebay.com/oauth/api_scope/commerce.identity.readonly",
]

GOOGLE_SHEETS_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

MAX_CONCURRENT_UPLOADS = 5


class EbayConfig(BaseSettings):
    client_id: str
    client_secret: str
    redirect_uri: str
    dev_id: str
    sandbox: bool = False
    token_file_prod: str = "creds/ebay_tokens.json"
    token_file_sandbox: str = "creds/ebay_tokens_dev.json"

    model_config = SettingsConfigDict(env_prefix="EBAY_")

    @property
    def token_file(self) -> str:
        return self.token_file_sandbox if self.sandbox else self.token_file_prod

    @property
    def auth_base_url(self) -> str:
        return (
            "https://auth.sandbox.ebay.com" if self.sandbox else "https://auth.ebay.com"
        )

    @property
    def api_base_url(self) -> str:
        return (
            "https://api.sandbox.ebay.com" if self.sandbox else "https://api.ebay.com"
        )

class GoogleAIStudioConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="GOOGLE_AI_STUDIO_")

    api_key: str

class GoogleConfig(BaseSettings):
    worksheet_name: str = "LREbay"
    inputs_sheet: str = "LRInputs"
    listings_sheet: str = "Listings"
    images_sheet: str = "Images"
    service_account_file: str
    drive_mount: str

    model_config = SettingsConfigDict(env_prefix="GOOGLE_")

    @field_validator("service_account_file")
    @classmethod
    def validate_service_account_file_exists(cls, value: str) -> str:
        file_path = Path(value)
        if not file_path.exists():
            raise ValueError(f"Service account file not found: {value}")
        return value


class AppConfig(BaseSettings):
    ebay: EbayConfig = Field(default_factory=EbayConfig)
    google: GoogleConfig = Field(default_factory=GoogleConfig)
    google_ai: GoogleAIStudioConfig = Field(default_factory=GoogleAIStudioConfig)

    model_config = SettingsConfigDict(case_sensitive=False)
