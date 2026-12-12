import Link from "next/link";
import { SiteHeader } from "../components/site-header";

export default function CheckoutPage() {
    return (
        <div className="flex flex-1 flex-col bg-[#faf8f4] text-stone-900">
            <SiteHeader />
            <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col items-center justify-center px-6 py-24 text-center">
                <p className="text-[10px] uppercase tracking-[0.35em] text-amber-800">Checkout</p>
                <h1 className="mt-4 font-serif text-5xl font-medium tracking-wide">Coming Soon</h1>
                <p className="mt-6 max-w-md text-sm leading-relaxed text-stone-500">
                    We&apos;re putting the finishing touches on a seamless checkout experience. Your cart is saved
                    and will be waiting for you.
                </p>
                <Link
                    href="/cart"
                    className="mt-10 border border-stone-900 px-8 py-3 text-xs uppercase tracking-[0.25em] transition hover:bg-stone-900 hover:text-amber-100"
                >
                    Back to cart
                </Link>
            </main>
        </div>
    );
}
