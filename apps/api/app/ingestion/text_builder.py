from collections.abc import Mapping
from typing import Any


def build_product_text(product: Mapping[str, Any]) -> str:

    lines = [
        f"Product: {product['name']}",
    ]

    if product.get("category"):
        lines.append(f"Category: {product['category']}")

    if product.get("description"):
        lines.append(f"Description: {product['description']}")

    attributes = product.get("attributes") or {}
    attribute_items = []
    if attributes:
        # attribute_items.append("Attributes:")

        for key, value in sorted(attributes.items()):
            if value is None:
                continue

            if isinstance(value, list):
                value = [item for item in value if item is not None]
                if not value:
                    continue
                value = ", ".join(map(str, value))

            attribute_items.append(f"- {key}: {value}")
    if attribute_items:
        lines.append("Attributes:")
        lines.extend(attribute_items)
    return "\n".join(lines)


def build_faq_text(faq: Mapping[str, Any]) -> str:

    lines = [
        f"Question: {faq['question']}",
        f"Answer: {faq['answer']}",
    ]

    if faq.get("category"):
        lines.append(f"Category: {faq['category']}")

    return "\n".join(lines)
