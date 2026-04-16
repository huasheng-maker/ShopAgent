PRODUCT_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "product_search",
        "description": "Search for products in the catalog using text query or image. Returns matching products with details.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query text describing the product"
                },
                "min_price": {
                    "type": "number",
                    "description": "Minimum price filter (optional)"
                },
                "max_price": {
                    "type": "number",
                    "description": "Maximum price filter (optional)"
                },
                "category": {
                    "type": "string",
                    "description": "Product category filter (optional)"
                },
                "top_k": {
                    "type": "integer",
                    "description": "Number of results to return, default 5",
                    "default": 5
                }
            },
            "required": ["query"]
        }
    }
}

TOOLS = [PRODUCT_SEARCH_TOOL]
