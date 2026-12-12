"use client";

import { useState } from "react";
import { useCart, type CartItem } from "./cart-provider";

export function AddToCartButton({ product }: { product: Omit<CartItem, "qty"> }) {
    const { add } = useCart();
    const [added, setAdded] = useState(false);

    return (
        <button
            onClick={() => {
                add(product);
                setAdded(true);
                setTimeout(() => setAdded(false), 1200);
            }}
            className="border border-stone-900 px-3 py-1.5 text-[11px] uppercase tracking-[0.15em] text-stone-900 transition hover:bg-stone-900 hover:text-amber-100"
        >
            {added ? "Added ✓" : "Add to cart"}
        </button>
    );
}
