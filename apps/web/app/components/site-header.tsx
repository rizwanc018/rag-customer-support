import Link from "next/link";
import { CartLink } from "./cart/cart-link";

export function SiteHeader() {
    return (
        <header className="sticky top-0 z-10 border-b border-stone-800 bg-black/95 text-stone-100 backdrop-blur">
            <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
                <Link href="/" className="font-serif text-2xl font-medium uppercase tracking-[0.3em]">
                    Maison<span className="text-amber-500">Ease</span>
                </Link>
                <nav className="hidden gap-6 text-xs uppercase tracking-[0.2em] text-stone-400 sm:flex">
                    <Link href="/#products" className="hover:text-amber-400">
                        Products
                    </Link>
                    <Link href="/#features" className="hover:text-amber-400">
                        Why us
                    </Link>
                </nav>
                <CartLink />
            </div>
        </header>
    );
}
