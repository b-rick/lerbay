"""Sample eBay API XML responses for testing."""

# OAuth token exchange success response
OAUTH_TOKEN_RESPONSE = {
    "access_token": "test_access_token_12345",
    "refresh_token": "test_refresh_token_67890",
    "expires_in": 7200,
    "token_type": "Bearer",
}

# OAuth token refresh success response
OAUTH_REFRESH_RESPONSE = {
    "access_token": "test_access_token_refreshed",
    "expires_in": 7200,
    "token_type": "Bearer",
}

# UploadSiteHostedPictures success XML response
UPLOAD_PICTURE_SUCCESS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<UploadSiteHostedPicturesResponse xmlns="urn:ebay:apis:eBLBaseComponents">
    <Ack>Success</Ack>
    <Timestamp>2025-01-01T12:00:00.000Z</Timestamp>
    <SiteHostedPictureDetails>
        <PictureFormat>JPEG</PictureFormat>
        <FullURL>https://i.ebayimg.com/pictures/test_image.jpg</FullURL>
        <UseByDate>2025-12-31T23:59:59.000Z</UseByDate>
    </SiteHostedPictureDetails>
</UploadSiteHostedPicturesResponse>
"""

# UploadSiteHostedPictures error XML response
UPLOAD_PICTURE_ERROR_XML = """<?xml version="1.0" encoding="UTF-8"?>
<UploadSiteHostedPicturesResponse xmlns="urn:ebay:apis:eBLBaseComponents">
    <Ack>Failure</Ack>
    <Timestamp>2025-01-01T12:00:00.000Z</Timestamp>
    <Errors>
        <Error>
            <ErrorCode>1</ErrorCode>
            <LongMessage>Invalid image format</LongMessage>
        </Error>
    </Errors>
</UploadSiteHostedPicturesResponse>
"""

# GetCategoryTree taxonomy response
GET_CATEGORY_TREE_RESPONSE = {
    "rootCategoryNode": {
        "category": {
            "categoryId": "0",
            "categoryName": "Root",
        },
        "childCategoryTreeNodes": [
            {
                "category": {
                    "categoryId": "185098",
                    "categoryName": "Clothing, Shoes & Accessories",
                },
                "childCategoryTreeNodes": [
                    {
                        "category": {
                            "categoryId": "15687",
                            "categoryName": "Women's Clothing",
                        },
                    },
                    {
                        "category": {
                            "categoryId": "15696",
                            "categoryName": "Men's Clothing",
                        },
                    },
                ],
            },
        ],
    }
}

# GetItem response XML
GET_ITEM_SUCCESS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<GetItemResponse xmlns="urn:ebay:apis:eBLBaseComponents">
    <Ack>Success</Ack>
    <Timestamp>2025-01-01T12:00:00.000Z</Timestamp>
    <Item>
        <ItemID>123456789</ItemID>
        <Title>Test Item</Title>
        <SellingStatus>
            <ListingStatus>Active</ListingStatus>
            <CurrentPrice>99.99</CurrentPrice>
        </SellingStatus>
        <ListingDetails>
            <StartTime>2025-01-01T10:00:00Z</StartTime>
        </ListingDetails>
    </Item>
</GetItemResponse>
"""

# AddItem success XML response
ADD_ITEM_SUCCESS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<AddItemResponse xmlns="urn:ebay:apis:eBLBaseComponents">
    <Ack>Success</Ack>
    <Timestamp>2025-01-01T12:00:00.000Z</Timestamp>
    <ItemID>123456789</ItemID>
</AddItemResponse>
"""

ADD_ITEM_ERROR_XML = """<?xml version="1.0" encoding="UTF-8"?>
<AddItemResponse xmlns="urn:ebay:apis:eBLBaseComponents">
    <Ack>Failure</Ack>
    <Timestamp>2025-01-01T12:00:00.000Z</Timestamp>
    <Errors>
        <Error>
            <ErrorCode>1</ErrorCode>
            <ShortMessage>Invalid image format</ShortMessage>
            <LongMessage>Invalid image format</LongMessage>
            <SeverityCode>Error</SeverityCode>
        </Error>
    </Errors>
</AddItemResponse>
"""

# AddItem with multiple errors (warning + error)
ADD_ITEM_MULTIPLE_ERRORS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<AddItemResponse xmlns="urn:ebay:apis:eBLBaseComponents">
    <Ack>Failure</Ack>
    <Timestamp>2026-01-04T12:00:00.000Z</Timestamp>
    <Errors>
        <Error>
            <ErrorCode>21917236</ErrorCode>
            <ShortMessage>Funds may be unavailable</ShortMessage>
            <LongMessage>Funds may be on hold for a period of time.</LongMessage>
            <SeverityCode>Warning</SeverityCode>
        </Error>
        <Error>
            <ErrorCode>240</ErrorCode>
            <ShortMessage>The item can't be listed or modified.</ShortMessage>
            <LongMessage>The item can't be listed or modified.</LongMessage>
            <SeverityCode>Error</SeverityCode>
        </Error>
    </Errors>
</AddItemResponse>
"""

# AddItem with warning only (should succeed)
ADD_ITEM_WARNING_XML = """<?xml version="1.0" encoding="UTF-8"?>
<AddItemResponse xmlns="urn:ebay:apis:eBLBaseComponents">
    <Ack>Warning</Ack>
    <Timestamp>2026-01-04T12:00:00.000Z</Timestamp>
    <ItemID>987654321</ItemID>
    <Errors>
        <Error>
            <ErrorCode>21917236</ErrorCode>
            <ShortMessage>Funds may be unavailable</ShortMessage>
            <LongMessage>Funds may be on hold for a period of time.</LongMessage>
            <SeverityCode>Warning</SeverityCode>
        </Error>
    </Errors>
</AddItemResponse>
"""

# AddItem with postage error
ADD_ITEM_POSTAGE_ERROR_XML = """<?xml version="1.0" encoding="UTF-8"?>
<AddItemResponse xmlns="urn:ebay:apis:eBLBaseComponents">
    <Ack>Failure</Ack>
    <Timestamp>2026-01-04T12:00:00.000Z</Timestamp>
    <Errors>
        <Error>
            <ErrorCode>240</ErrorCode>
            <ShortMessage>The item can't be listed.</ShortMessage>
            <LongMessage>Lower your delivery charges. Max postage is $7.</LongMessage>
            <SeverityCode>Error</SeverityCode>
        </Error>
    </Errors>
</AddItemResponse>
"""

GET_ITEM_ERROR_XML = """<?xml version="1.0" encoding="UTF-8"?>
<GetItemResponse xmlns="urn:ebay:apis:eBLBaseComponents">
    <Ack>Failure</Ack>
    <Timestamp>2025-01-01T12:00:00.000Z</Timestamp>
    <Errors>
        <Error>
            <ErrorCode>1</ErrorCode>
            <LongMessage>Invalid image format</LongMessage>
        </Error>
    </Errors>
</GetItemResponse>
"""

# Sample inventory item data
INVENTORY_ITEM_DATA = {
    "sku": "TEST-SKU-001",
    "condition": "NEW",
    "packageWeightAndSize": {
        "dimensions": {
            "height": 10,
            "length": 20,
            "width": 15,
            "unit": "INCH",
        },
        "weight": {
            "unit": "POUND",
            "value": 1.5,
        },
    },
}

# Sample offer data
OFFER_DATA = {
    "sku": "TEST-SKU-001",
    "marketplaceId": "EBAY_AU",
    "format": "FIXED_PRICE",
    "pricingSummary": {
        "price": {
            "value": "99.99",
            "currency": "AUD",
        },
    },
    "quantity": 5,
}
