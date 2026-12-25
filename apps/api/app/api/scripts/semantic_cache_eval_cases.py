from pprint import pprint

FAQ_IDS = {
    "tracking": "0e574180-1e40-4ef0-8b7c-1750f3eb2fc3",
    "payment": "15ba7bb5-ccba-4af1-85dd-29de5ef7a314",
    "cancellation": "37dab653-d89d-477d-a1f9-ed4c837d706b",
    "payment_failure": "50a7a32b-9f32-40a1-a5ef-00a64f8b8a88",
    "exchange": "59b972d8-a8c1-47e7-8196-6184cce34b4e",
    "address_change": "641a2e03-2b98-47b3-99a9-845101bb5b09",
    "damaged_product": "6a109ec2-4532-490c-9317-32cd16df277b",
    "international_shipping": "82298278-a462-4414-b76a-948d6a627df7",
    "return": "8bc08693-4ded-440f-b4b4-356a2428fc8d",
    "free_shipping": "c8c7c9d2-345a-4df1-b001-c26b4e645f11",
    "refund": "e4807190-3bd5-4baa-8e33-23349d05179c",
    "delivery": "fb24f3fe-faaa-46d1-b2db-500d6fa52e3d",
}
POSITIVE_CASES = [
    ("Where can I track my package?", "tracking"),
    ("How do I check my order status?", "tracking"),
    ("What payment options are available?", "payment"),
    ("Which payment methods are supported?", "payment"),
    ("Is it possible to cancel my purchase?", "cancellation"),
    ("How can I cancel an order?", "cancellation"),
    ("My payment went through but no order was created.", "payment_failure"),
    ("Money was debited but my purchase failed.", "payment_failure"),
    ("Can I swap an item for another size?", "exchange"),
    ("Do you allow size exchanges?", "exchange"),
    ("Can I modify my shipping address?", "address_change"),
    ("How can I update my delivery address after ordering?", "address_change"),
    ("What should I do if my item arrives broken?", "damaged_product"),
    ("I received the wrong item. What should I do?", "damaged_product"),
    ("Do you deliver outside India?", "international_shipping"),
    ("Is overseas shipping available?", "international_shipping"),
    ("What are your product return rules?", "return"),
    ("How many days do I have to return an unused item?", "return"),
    ("Do you provide free delivery?", "free_shipping"),
    ("What is the minimum order amount for free shipping?", "free_shipping"),
    ("How many days does a return refund take?", "refund"),
    ("When will I get my refund after returning an item?", "refund"),
    ("What is the usual delivery time?", "delivery"),
    ("How many days does shipping normally take?", "delivery"),
]
NEGATIVE_CASES = [
    ("Do you deliver on Sundays?", None),
    ("Can I exchange a product for a different color?", None),
    ("Who pays for return shipping?", None),
    ("Can I return a product without its original packaging?", None),
    ("Can I change my payment method after ordering?", None),
    ("Do you provide gift wrapping?", None),
    ("What are your international shipping charges?", None),
    ("Can I schedule delivery for a specific time?", None),
    ("Do you offer installment payments?", None),
    ("Can I combine two separate orders?", None),
    ("Do your products come with a warranty?", None),
    ("Can I exchange an item multiple times?", None),
]
TEST_CASES = [
    {
        "query": query,
        "expected_faq_id": FAQ_IDS[label] if label else None,
    }
    for query, label in POSITIVE_CASES + NEGATIVE_CASES
]

if __name__ == "__main__":
    pprint(TEST_CASES)
