import logging
import os
from collections.abc import Callable
from typing import Literal, Union

import PIL.Image
from google import genai
from google.genai import types
from pydantic import Field, BaseModel

from config import AppConfig
from gsheets.GSheetsListingInputReader import InventoryItem, GSheetsListingInputReader
from gsheets.GWorkbook import GWorkbook
from utils import gdrive_path, image_files

PROMPT = """
WHAT YOU ARE SELLING:
You are selling item with internal code [{item_code}].
It is [{department}'s] clothing.

DESCRIPTION STYLE:

Youthful description

- Informal
- Brief
- Factual
- Minimal linking words
- Comment on occasion
- Comment on condition
- Comment on material
- Include brand 

EXAMPLE
1. "Floral Zara wrap dress with side zipper, has lining, lightly worn in great condition"
2. "Ankle length blue American Eagle jeans with stretch, well loved but in good condition, great for winter"
3. "Comfy Forecast blouse for work, functional necktie, lined, machine washable!"
4. "Striped Levi's red t-shirt in navy, 100% cotton fabric, standard fit with short sleeves and small embroidered chest logo, excellent pre-owned condition, ideal for daily wear."

RULES OF ENGAGEMENT:

DO NOT give ANY styling advice
DO NOT start the listing with "this"
DO NOT start the listing with a verb
DO NOT ever use second person
DO NOT state the origin 
DO NOT add content for a field if it cannot be verified
DO NOT list SKU / Item Number in the description 
"""

CATEGORIES = Literal[
    "Jeans", "Shorts", "Tops", "Dresses", "Coats/Jackets/Vests",
    "Pants", "Skirts", "Suits", "Jumpers", "Activewear - Pants",
    "Activewear - Shorts", "Activewear - Tops", "Activewear - Sports Bras", "Bag"
]

CONDITIONS = Literal[
    "New (With Tags)", "New (Without Tags)", "New (With Imperfections)",
    "Pre-Owned Excellent", "Pre-Owned Good", "Pre-Owned Fair"
]

SIZE_TYPE = Union[Literal["XXS", "XS", "S", "M", "L", "XL"], str, int]

class PromptItemSchema(BaseModel):
    title: str = Field(description="Concise objective SEO-Optimized title")
    description: str = Field(description="Purely Factual Visual Description of item")
    category: CATEGORIES
    dress_length: str = Field(description="Length if applicable, otherwise 'N/A'")
    size: SIZE_TYPE = Field(description="Size: use XXS-XL or a numeric value like 4, 10, 32, etc.")
    colour: str
    brand: str
    style: str
    type: str
    condition: CONDITIONS
    item_number: str = Field(description="SKU or Item number identifying the items product code")

    @classmethod
    def prompt_schema_to_inventory_item(cls, image_folder: str, department: str, prompt: PromptItemSchema) -> InventoryItem:
        return InventoryItem(
            image_folder=image_folder,
            department=department,
            title=prompt.title,
            description=prompt.description,
            buy_now_price=0.0,
            category=prompt.category,
            dress_length=prompt.dress_length,
            size=str(prompt.size),
            colour=prompt.colour,
            brand=prompt.brand,
            style=prompt.style,
            type=prompt.type,
            condition=prompt.condition,
            start_price=0.0,
            reserve_price=0.0,
            listing_duration=7,
            dispatch_time_max=3,
            quantity=1,
            postal_code=0,
        )

logger = logging.getLogger(__name__)

def department_categorisation(image_folder: str) -> str | None:
    if "RY" in image_folder or "ZS" in image_folder:
        return "Men"
    return "Women"

def generate_prompt(department: str, item_code: str) -> str:
    return PROMPT.format(department=department, item_code=item_code)

class GeminiImageClassifier:
    def __init__(self, config: AppConfig):
        self.client = genai.Client(api_key=config.google_ai.api_key)
        self.gdrive_mount = config.google.drive_mount

    def categorise_images(
        self,
        image_folder: str,
        log: Callable[[str], None] | None = None,
    ) -> InventoryItem:
        def emit(msg: str):
            if log:
                log(msg)

        emit(f"Starting processing {image_folder}")

        image_folder_path = gdrive_path(self.gdrive_mount, image_folder)
        images = image_files(image_folder_path)
        emit(f"Found {len(images)} images in {image_folder}")
        department = department_categorisation(image_folder)
        item_code = ' '.join(image_folder.split('-')[1:])
        prompt = generate_prompt(department, item_code)

        emit("Loading images into memory...")
        loaded_images = [
            PIL.Image.open(os.path.join(image_folder_path, image)) for image in images
        ]

        emit("Issuing categorization prompt...")
        response = self.client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=[prompt, *loaded_images],
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
                response_mime_type="application/json",
                response_schema=PromptItemSchema,
            ),
        )

        result = response.parsed
        emit(f"Generated description: {result.description}")
        return PromptItemSchema.prompt_schema_to_inventory_item(image_folder, department, result)


if __name__ == '__main__':
    config = AppConfig()
    client = GeminiImageClassifier(config)
    generated_item = client.categorise_images('EY-Leggings-Lulu Lemon-Red')
    print(generated_item.description)
    print(generated_item)