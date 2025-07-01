"""Mock Google Sheets data for testing."""

import pandas as pd

LISTING_INPUT_DATA = {
    "image_folder": ["Item1", "Item2"],
    "title": ["Test Item 1", "Test Item 2"],
    "description": ["A great test item", "Another test item"],
    "buy_now_price": [150.00, 200.00],
    "category": ["Dresses", "Dresses"],
    "dress_length": ["Long", "Long"],
    "size": ["M", "L"],
    "colour": ["Red", "Blue"],
    "brand": ["Test Brand", "Test Brand"],
    "style": ["Casual", "Formal"],
    "type": ["Dress", "Dress"],
    "department": ["Women", "Women"],
    "condition": ["New (With Tags)", "New (With Tags)"],
    "start_price": [99.99, 149.99],
    "reserve_price": [0.0, 0.0],
    "listing_duration": [10, 10],
    "dispatch_time_max": [3, 3],
    "quantity": [1, 1],
    "postal_code": [2000, 2000],
}

LISTING_INPUT_DF = pd.DataFrame(LISTING_INPUT_DATA)

LISTING_INPUT_ROW = {
    "image_folder": "Item1",
    "title": "Test Dress",
    "description": "A beautiful dress",
    "buy_now_price": 150.00,
    "category": "Dresses",
    "dress_length": "Long",
    "size": "M",
    "colour": "Red",
    "brand": "Test Brand",
    "style": "Casual",
    "type": "Dress",
    "department": "Women",
    "condition": "New (With Tags)",
    "start_price": 99.99,
    "reserve_price": 0.0,
    "listing_duration": 10,
    "dispatch_time_max": 3,
    "quantity": 1,
    "postal_code": 2000,
}

LISTING_OUTPUT_DATA = {
    "title": ["Test Item 1", "Listed Item 2"],
    "listing_status": ["active", "active"],
    "item_id": [123456789, 987654321],
    "item_url": [
        "https://www.ebay.com.au/itm/123456789",
        "https://www.ebay.com.au/itm/987654321",
    ],
    "start_time": ["2025-01-01T10:00:00Z", "2024-12-01T10:00:00Z"],
}

LISTING_OUTPUT_DF = pd.DataFrame(LISTING_OUTPUT_DATA)

IMAGE_UPLOAD_DATA = {
    "status": ["Success", "Success", "Failure"],
    "image_name": ["image1", "image2", "image1"],
    "image_folder": ["Item1", "Item1", "Item2"],
    "image_url": [
        "https://i.ebayimg.com/image1.jpg",
        "https://i.ebayimg.com/image2.jpg",
        "",
    ],
    "image_format": ["JPEG", "JPEG", ""],
    "use_by_date": [
        "2025-12-31T23:59:59Z",
        "2025-12-31T23:59:59Z",
        "",
    ],
    "upload_timestamp": [
        "2025-01-01T12:00:00Z",
        "2025-01-01T12:00:00Z",
        "2025-01-01T12:30:00Z",
    ],
}

IMAGE_UPLOAD_DF = pd.DataFrame(IMAGE_UPLOAD_DATA)


def create_mock_sheet_get_all_records():
    return {
        "records": [
            {
                "title": "Test Item 1",
                "item_id": "123456789",
                "listing_status": "Active",
            },
            {
                "title": "Test Item 2",
                "item_id": "987654321",
                "listing_status": "Ended",
            },
        ]
    }


def image_upload_data(image_folder: str) -> dict:
    return {
        "status": ["Success", "Success", "Failure", "Success"],
        "image_name": ["image1", "image2", "image3", "image3"],
        "image_folder": [image_folder, image_folder, image_folder, "Item2"],
        "image_url": [
            "https://i.ebayimg.com/image1.jpg",
            "https://i.ebayimg.com/image2.jpg",
            "",
            "https://i.ebayimg.com/image3.jpg",
        ],
        "image_format": ["JPEG", "JPEG", "", "JPEG"],
        "use_by_date": [
            "2025-12-31T23:59:59Z",
            "2025-12-31T23:59:59Z",
            "",
            "2025-12-31T23:59:59Z",
        ],
        "upload_timestamp": [
            "2025-01-01T12:00:00Z",
            "2025-01-01T12:00:00Z",
            "",
            "2025-01-01T12:00:00Z",
        ],
    }
