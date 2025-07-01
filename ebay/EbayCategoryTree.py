import logging
from typing import Any

logger = logging.getLogger(__name__)


class EbayCategoryNode:
    def __init__(
        self, category_data: dict[str, Any], parent: EbayCategoryNode | None = None
    ):
        self.category_id = category_data["category"]["categoryId"]
        self.category_name = category_data["category"]["categoryName"]
        self.parent = parent
        self.children = {}

        if "childCategoryTreeNodes" in category_data:
            for child_data in category_data["childCategoryTreeNodes"]:
                child_node = EbayCategoryNode(child_data, parent=self)
                self.children[child_node.category_id] = child_node

    def get_subcategories(self) -> list[EbayCategoryNode]:
        return list(self.children.values())


class EbayCategoryTree:
    def __init__(self, taxonomy_data: dict[str, Any]):
        self.root = EbayCategoryNode(taxonomy_data["rootCategoryNode"])
        self._category_index = {}
        self._build_index()

    def _build_index(self):
        def _index_recursive(node):
            self._category_index[node.category_id] = node
            for child in node.children.values():
                _index_recursive(child)

        _index_recursive(self.root)

    def get_category_by_id(self, category_id: str) -> EbayCategoryNode | None:
        return self._category_index.get(category_id)

    def print_tree_by_ids(self, node: EbayCategoryNode | None = None, depth: int = 0):
        if node is None:
            node = self.root

        indent = "  " * depth
        logger.info(f"{indent}{node.category_id}: {node.category_name}")

        for child in node.children.values():
            self.print_tree_by_ids(child, depth + 1)
