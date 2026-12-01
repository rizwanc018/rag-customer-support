insert into public.products (
    name,
    description,
    price_paise,
    currency,
    category,
    attributes
)
values
(
    'Nike Air Max',
    'Comfortable running shoes designed for everyday use.',
    129900,
    'INR',
    'Footwear',
    '{"color": "Black", "fabric": "Mesh", "size_system": "UK", "sizes": ["8", "9", "10"], "gender": "Men"}'::jsonb
),
(
    'Adidas Ultraboost',
    'Cushioned running shoes built for long-distance runs.',
    149900,
    'INR',
    'Footwear',
    '{"color": "White", "fabric": "Knit", "size_system": "UK", "sizes": ["7", "8", "9", "10"], "gender": "Men"}'::jsonb
),
(
    'Puma Flex Runner',
    'Lightweight running shoes with a flexible sole for daily jogging.',
    79900,
    'INR',
    'Footwear',
    '{"color": "Pink", "fabric": "Mesh", "size_system": "UK", "sizes": ["4", "5", "6", "7"], "gender": "Women"}'::jsonb
),
(
    'Classic Leather Formal Shoes',
    'Polished lace-up shoes suited for office wear and formal events.',
    249900,
    'INR',
    'Footwear',
    '{"color": "Brown", "material": "Leather", "size_system": "UK", "sizes": ["7", "8", "9", "10", "11"], "gender": "Men"}'::jsonb
),
(
    'Men''s Cotton Crew Neck T-Shirt',
    'Soft, breathable t-shirt for casual everyday wear.',
    49900,
    'INR',
    'Clothing',
    '{"color": "Navy Blue", "fabric": "Cotton", "sizes": ["S", "M", "L", "XL"], "gender": "Men"}'::jsonb
),
(
    'Women''s Dry-Fit Sports T-Shirt',
    'Quick-drying t-shirt designed for workouts and running.',
    69900,
    'INR',
    'Clothing',
    '{"color": "Teal", "fabric": "Polyester", "sizes": ["XS", "S", "M", "L"], "gender": "Women"}'::jsonb
),
(
    'Slim Fit Denim Jeans',
    'Stretchable slim fit jeans with a classic five-pocket design.',
    159900,
    'INR',
    'Clothing',
    '{"color": "Dark Blue", "fabric": "Denim", "sizes": ["30", "32", "34", "36"], "gender": "Men"}'::jsonb
),
(
    'Fleece Hooded Sweatshirt',
    'Warm hoodie with a front pocket, ideal for cool weather.',
    119900,
    'INR',
    'Clothing',
    '{"color": "Grey", "fabric": "Fleece", "sizes": ["M", "L", "XL"], "gender": "Unisex"}'::jsonb
),
(
    'Water-Resistant Laptop Backpack',
    'Backpack with a padded laptop compartment and multiple storage pockets.',
    189900,
    'INR',
    'Bags',
    '{"color": "Black", "material": "Polyester", "capacity_litres": 25, "laptop_size_inches": 15.6}'::jsonb
),
(
    'Stainless Steel Water Bottle',
    'Insulated bottle that keeps drinks hot or cold for hours.',
    59900,
    'INR',
    'Accessories',
    '{"color": "Silver", "material": "Stainless Steel", "capacity_ml": 750}'::jsonb
);

insert into public.faqs (
    question,
    answer,
    category
)
values
(
    'What is your return policy?',
    'Products can be returned within 30 days of delivery, provided they are unused and in their original packaging.',
    'Returns'
),
(
    'How long does delivery take?',
    'Standard delivery usually takes 3-5 business days.',
    'Shipping'
),
(
    'Do you offer free shipping?',
    'Yes, we offer free shipping on orders above ₹999.',
    'Shipping'
),
(
    'How can I track my order?',
    'Once your order ships, we send you a tracking link by email. You can use it to check the latest delivery status.',
    'Shipping'
),
(
    'Do you ship internationally?',
    'No, we currently deliver only within India.',
    'Shipping'
),
(
    'How long does it take to get a refund?',
    'Refunds are processed within 5-7 business days after we receive and inspect the returned product.',
    'Returns'
),
(
    'Can I exchange a product for a different size?',
    'Yes, you can request a size exchange within 30 days of delivery if the product is unused and in its original packaging. Exchanges depend on stock availability.',
    'Returns'
),
(
    'What payment methods do you accept?',
    'We accept UPI, credit cards, debit cards, net banking and cash on delivery.',
    'Payments'
),
(
    'What should I do if money was deducted but my order was not placed?',
    'The amount is usually refunded automatically within 5-7 business days. If you do not receive it, contact our support team with your transaction details.',
    'Payments'
),
(
    'Can I cancel my order?',
    'You can cancel your order any time before it is shipped. After it has shipped, you can return it once it is delivered.',
    'Orders'
),
(
    'Can I change my delivery address after placing an order?',
    'You can change the delivery address before the order is shipped by contacting our support team.',
    'Orders'
),
(
    'What should I do if I receive a damaged or wrong product?',
    'Contact our support team within 48 hours of delivery with your order details and photos of the product. We will arrange a replacement or refund.',
    'Orders'
),
(
    'How can I contact a human support agent?',
    'Ask in this chat to speak with a human agent, and your request will be passed to our support team.',
    'Support'
);