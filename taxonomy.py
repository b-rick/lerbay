import logging

from config import AppConfig
from ebay.EbayOAuthManager import EbayOAuthManager
from ebay.EbayTaxonomyManager import EbayTaxonomyManager

logger = logging.getLogger(__name__)

if __name__ == "__main__":
    config = AppConfig()

    oauth_manager = EbayOAuthManager(config.ebay)
    oauth_manager.init()

    tax_manager = EbayTaxonomyManager(oauth_manager)

    categories = tax_manager.get_category_tree("0")
    from ebay.EbayCategoryTree import EbayCategoryTree

    tree = EbayCategoryTree(categories)
    category_node = tree.get_category_by_id("0")
    sub_categories = category_node.get_subcategories()
    clothes = tree.get_category_by_id("185098")
    clothes_sub_categories = clothes.get_subcategories()
    for clothe_sub_category in clothes_sub_categories:
        logger.info(
            f"{clothe_sub_category.category_id} {clothe_sub_category.category_name}"
        )
