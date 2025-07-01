from datetime import datetime, timedelta

TEST_EBAY_CONFIG = {
    "client_id": "test_client_id",
    "client_secret": "test_client_secret",
    "dev_id": "test_dev_id",
    "redirect_uri": "https://example.com/callback",
    "sandbox": False,
    "token_file_prod": "/tmp/ebay_tokens.json",
    "token_file_sandbox": "/tmp/ebay_tokens_sandbox.json",
}

TEST_GOOGLE_CONFIG = {
    "service_account_file": "test_service_account.json",
    "spreadsheet_id": "test_spreadsheet_id",
    "listings_sheet": "Listings",
    "images_sheet": "Images",
    "drive_mount": "/mnt/google_drive",
}

SAMPLE_INVENTORY_ITEM = {
    "title": "Test Item",
    "description": "A test item description",
    "price": 99.99,
    "buy_it_now_price": 150.00,
    "quantity": 1,
    "category_id": "185098",
    "item_specifics": {
        "Brand": "Test Brand",
        "Size": "M",
        "Color": "Red",
    },
    "image_folder": "Item1",
}

SAMPLE_LISTING = {
    "title": "Test Item",
    "item_id": 123456789,
    "listing_status": "Active",
    "current_price": 99.99,
    "start_time": "2025-01-01T10:00:00Z",
    "end_time": "2025-01-11T10:00:00Z",
}

SAMPLE_PICTURE_UPLOAD_RESULT = {
    "status": "SUCCESS",
    "image_name": "test_image",
    "image_folder": "Item1",
    "image_format": "JPEG",
    "image_url": "https://i.ebayimg.com/test_image.jpg",
    "use_by_date": "2025-12-31T23:59:59Z",
    "upload_timestamp": "2025-01-01T12:00:00Z",
}

SAMPLE_TOKENS = {
    "access_token": "test_access_token_12345",
    "refresh_token": "test_refresh_token_67890",
    "expires_in": 7200,
    "token_type": "Bearer",
}

SAMPLE_STORED_TOKENS = {
    "access_token": "test_access_token_12345",
    "refresh_token": "test_refresh_token_67890",
    "token_expires_at": (datetime.now() + timedelta(hours=2)).isoformat(),
    "refresh_expires_at": (datetime.now() + timedelta(days=547)).isoformat(),
}
