"use client";

import Link from "next/link";
import { SiteHeader } from "../components/site-header";
import { useCart } from "../components/cart/cart-provider";
import { ProductIcon } from "../components/product-icon";
import { formatPrice } from "@/lib/products";

export default function CartPage() {
    const { items, ready, totalPaise, setQty, remove, clear } = useCart();
    const currency = items[0]?.currency ?? "INR";

    return (
        <div className="flex flex-1 flex-col bg-[#faf8f4] text-stone-900">
            <SiteHeader />
            <main className="mx-auto w-full max-w-4xl flex-1 px-6 py-16">
                <h1 className="font-serif text-4xl font-medium tracking-wide">Your Cart</h1>

                {!ready ? null : items.length === 0 ? (
                    <div className="mt-12 text-center">
                        <p className="text-stone-500">Your cart is empty.</p>
                        <Link
                            href="/#products"
                            className="mt-6 inline-block border border-stone-900 px-6 py-2.5 text-xs uppercase tracking-[0.2em] hover:bg-stone-900 hover:text-amber-100"
                        >
                            Continue shopping
                        </Link>
                    </div>
                ) : (
                    <>
                        <ul className="mt-10 divide-y divide-stone-200 border-y border-stone-200">
                            {items.map((i) => (
                                <li key={i.id} className="flex items-center gap-4 py-5">
                                    <div className="flex h-20 w-20 shrink-0 items-center justify-center overflow-hidden bg-stone-200 text-3xl">
                                        <ProductIcon name={i.name} category={i.category} fill />
                                    </div>
                                    <div className="min-w-0 flex-1">
                                        <p className="text-[10px] uppercase tracking-[0.25em] text-amber-800">
                                            {i.category}
                                        </p>
                                        <h2 className="truncate font-serif text-xl">{i.name}</h2>
                                        <p className="text-sm text-stone-500">
                                            {formatPrice(i.price_paise, i.currency)}
                                        </p>
                                    </div>
                                    <div className="flex items-center border border-stone-300">
                                        <button
                                            aria-label="Decrease quantity"
                                            onClick={() => setQty(i.id, i.qty - 1)}
                                            className="px-3 py-1 hover:bg-stone-200"
                                        >
                                            −
                                        </button>
                                        <span className="w-8 text-center text-sm">{i.qty}</span>
                                        <button
                                            aria-label="Increase quantity"
                                            onClick={() => setQty(i.id, i.qty + 1)}
                                            className="px-3 py-1 hover:bg-stone-200"
                                        >
                                            +
                                        </button>
                                    </div>
                                    <div className="w-24 text-right font-serif text-lg">
                                        {formatPrice(i.price_paise * i.qty, i.currency)}
                                    </div>
                                    <button
                                        aria-label={`Remove ${i.name}`}
                                        onClick={() => remove(i.id)}
                                        className="text-stone-400 hover:text-stone-900"
                                    >
                                        ✕
                                    </button>
                                </li>
                            ))}
                        </ul>

                        <div className="mt-8 flex flex-col items-end gap-4">
                            <div className="flex w-full max-w-xs justify-between font-serif text-2xl">
                                <span>Subtotal</span>
                                <span>{formatPrice(totalPaise, currency)}</span>
                            </div>
                            <p className="text-xs text-stone-500">Shipping and taxes calculated at checkout.</p>
                            <div className="flex gap-3">
                                <button
                                    onClick={clear}
                                    className="border border-stone-300 px-5 py-2.5 text-xs uppercase tracking-[0.2em] text-stone-600 hover:border-stone-900"
                                >
                                    Clear cart
                                </button>
                                <Link
                                    href="/checkout"
                                    className="bg-stone-900 px-8 py-2.5 text-xs uppercase tracking-[0.2em] text-amber-100 hover:bg-black"
                                >
                                    Checkout
                                </Link>
                            </div>
                        </div>
                    </>
                )}
            </main>
        </div>
    );
}
