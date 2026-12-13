import { Suspense } from "react";
import Link from "next/link";
import { formatPrice, getProducts } from "@/lib/products";
import { SiteHeader } from "./components/site-header";
import { ProductIcon } from "./components/product-icon";
import { AddToCartButton } from "./components/cart/add-to-cart-button";

const BGS = [
    "from-stone-200 to-stone-300",
    "from-neutral-200 to-stone-300",
    "from-amber-100 to-stone-300",
    "from-stone-300 to-neutral-300",
];

async function CurrentYear() {
    "use cache";
    return <>{new Date().getFullYear()}</>;
}

type SP = { searchParams: Promise<{ category?: string }> };

async function ProductSection({ searchParams }: SP) {
    const { category: selected } = await searchParams;
    const allProducts = await getProducts();
    const categories = [
        ...new Set(allProducts.map((p) => p.category).filter((c): c is string => !!c)),
    ].sort();
    const products = selected ? allProducts.filter((p) => p.category === selected) : allProducts;

    return (
        <main id="products" className="mx-auto w-full max-w-6xl px-6 py-20">
            <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
                <h2 className="font-serif text-4xl font-medium tracking-wide">The Collection</h2>
                <div className="flex flex-wrap gap-2">
                    {["All", ...categories].map((c) => {
                        const active = (c === "All" && !selected) || c === selected;
                        return (
                            <Link
                                key={c}
                                href={
                                    c === "All"
                                        ? "/#products"
                                        : `/?category=${encodeURIComponent(c)}#products`
                                }
                                className={`border px-4 py-1.5 text-xs uppercase tracking-[0.2em] transition ${
                                    active
                                        ? "border-stone-900 bg-stone-900 text-amber-100"
                                        : "border-stone-300 bg-transparent text-stone-600 hover:border-amber-700 hover:text-amber-800"
                                }`}
                            >
                                {c}
                            </Link>
                        );
                    })}
                </div>
            </div>

            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                {products.map((p, i) => (
                    <article
                        key={p.id}
                        className="group flex flex-col overflow-hidden border border-stone-200 bg-white transition hover:border-amber-700/60 hover:shadow-xl"
                    >
                        <div
                            className={`flex h-56 items-center justify-center overflow-hidden bg-gradient-to-br ${BGS[i % BGS.length]} text-6xl grayscale-[30%]`}
                        >
                            <span className="flex h-full w-full items-center justify-center transition group-hover:scale-110">
                                <ProductIcon name={p.name} category={p.category} fill />
                            </span>
                        </div>
                        <div className="flex flex-1 flex-col p-4">
                            <span className="text-[10px] uppercase tracking-[0.25em] text-amber-800">
                                {p.category}
                            </span>
                            <h3 className="mt-2 font-serif text-xl font-medium">{p.name}</h3>
                            <p className="mt-1 line-clamp-2 text-sm text-stone-500">{p.description}</p>
                            <div className="mt-auto flex items-center justify-between pt-4">
                                <span className="font-serif text-xl text-stone-900">
                                    {formatPrice(p.price_paise, p.currency)}
                                </span>
                                <AddToCartButton
                                    product={{
                                        id: p.id,
                                        name: p.name,
                                        category: p.category,
                                        price_paise: p.price_paise,
                                        currency: p.currency,
                                    }}
                                />
                            </div>
                        </div>
                    </article>
                ))}
                {products.length === 0 && (
                    <p className="col-span-full text-center text-stone-500">No products found.</p>
                )}
            </div>
        </main>
    );
}

function ProductsSkeleton() {
    return (
        <main id="products" className="mx-auto w-full max-w-6xl px-6 py-20">
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
                {Array.from({ length: 8 }).map((_, i) => (
                    <div key={i} className="h-72 animate-pulse bg-stone-200" />
                ))}
            </div>
        </main>
    );
}

export default function Home({ searchParams }: SP) {
    return (
        <div className="flex flex-col flex-1 bg-[#faf8f4] text-stone-900">
            <SiteHeader />

            <section className="bg-gradient-to-b from-black via-stone-950 to-stone-900 text-stone-100">
                <div className="mx-auto max-w-6xl px-6 py-32 text-center">
                    <h1 className="font-serif text-5xl font-medium tracking-wide sm:text-7xl">
                        Crafted for those who<br />expect the exceptional
                    </h1>
                    <p className="mx-auto mt-6 max-w-xl text-sm leading-relaxed tracking-wide text-stone-400">
                        Curated luxury essentials, made to last a lifetime. Questions? Our AI assistant is just a
                        click away.
                    </p>
                    <a
                        href="#products"
                        className="mt-10 inline-block border border-amber-500 bg-amber-500 px-8 py-3 text-xs font-medium uppercase tracking-[0.25em] text-black transition hover:bg-transparent hover:text-amber-400"
                    >
                        Discover
                    </a>
                </div>
            </section>

            <Suspense fallback={<ProductsSkeleton />}>
                <ProductSection searchParams={searchParams} />
            </Suspense>

            <section id="features" className="border-t border-stone-200 bg-[#faf8f4]">
                <div className="mx-auto grid max-w-6xl gap-8 px-6 py-12 text-center sm:grid-cols-3">
                    {[
                        ["🚚", "Complimentary shipping", "On all orders over ₹2,000"],
                        ["↩️", "30-day returns", "Effortless, no questions asked"],
                        ["💬", "Concierge", "Chat with our AI assistant, 24/7"],
                    ].map(([icon, title, text]) => (
                        <div key={title}>
                            <div className="text-3xl">{icon}</div>
                            <h3 className="mt-3 font-serif text-xl">{title}</h3>
                            <p className="text-sm text-stone-500">{text}</p>
                        </div>
                    ))}
                </div>
            </section>

            <footer className="border-t border-stone-800 bg-black py-8 text-center text-xs uppercase tracking-[0.2em] text-stone-500">
                © <CurrentYear /> MaisonEase. All rights reserved.
            </footer>
        </div>
    );
}
