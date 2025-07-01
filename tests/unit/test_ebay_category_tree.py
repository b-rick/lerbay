from ebay.EbayCategoryTree import EbayCategoryNode, EbayCategoryTree
from tests.fixtures.ebay_responses import GET_CATEGORY_TREE_RESPONSE


class TestEbayCategoryNode:
    def test_category_node_happy_path(self):
        category_data = {
            "category": {
                "categoryId": "185098",
                "categoryName": "Clothing",
            },
            "childCategoryTreeNodes": [
                {
                    "category": {
                        "categoryId": "15687",
                        "categoryName": "Women",
                    },
                },
                {
                    "category": {
                        "categoryId": "15696",
                        "categoryName": "Men",
                    },
                },
            ],
        }

        node = EbayCategoryNode(category_data)

        assert node.category_id == "185098"
        assert node.category_name == "Clothing"
        assert node.parent is None
        assert len(node.children) == 2

        child_ids = list(node.children.keys())
        assert "15687" in child_ids
        assert "15696" in child_ids

        women_child = node.children["15687"]
        assert women_child.category_name == "Women"
        assert women_child.parent == node

    def test_category_node_unhappy_path(self):
        category_data = {
            "category": {
                "categoryId": "15687",
                "categoryName": "Women",
            },
        }

        node = EbayCategoryNode(category_data)

        assert node.category_id == "15687"
        assert node.category_name == "Women"
        assert len(node.children) == 0

        assert node.get_subcategories() == []


class TestEbayCategoryTree:
    def test_category_tree_happy_path(self):
        tree = EbayCategoryTree(GET_CATEGORY_TREE_RESPONSE)

        root = tree.root
        assert root.category_id == "0"
        assert root.category_name == "Root"

        assert tree.get_category_by_id("0") == root
        assert tree.get_category_by_id("185098") is not None
        assert tree.get_category_by_id("15687") is not None

        clothing = tree.get_category_by_id("185098")
        assert clothing.category_name == "Clothing, Shoes & Accessories"
        assert clothing.parent == root

        children = clothing.get_subcategories()
        assert len(children) == 2

    def test_category_tree_unhappy_path(self):
        tree = EbayCategoryTree(GET_CATEGORY_TREE_RESPONSE)

        result = tree.get_category_by_id("99999")
        assert result is None

        result = tree.get_category_by_id("")
        assert result is None

    def test_print_tree_by_ids(self, caplog):
        import logging

        tree = EbayCategoryTree(GET_CATEGORY_TREE_RESPONSE)

        with caplog.at_level(logging.INFO):
            tree.print_tree_by_ids()

        assert "0: Root" in caplog.text
        assert "185098" in caplog.text
