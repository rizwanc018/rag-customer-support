"use client";

import Link from "next/link";
import { useCart } from "./cart-provider";

export function CartLink() {
    const { count, ready } = useCart();
    return (
        <Link
            href="/cart"
            className="border border-amber-500/70 px-4 py-2 text-xs uppercase tracking-[0.15em] text-amber-400 hover:bg-amber-500 hover:text-black"
        >
            Cart ({ready ? count : 0})
        </Link>
    );
}
