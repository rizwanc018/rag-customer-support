"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

export type CartItem = {
    id: string;
    name: string;
    category: string | null;
    price_paise: number;
    currency: string;
    qty: number;
};

type CartContextValue = {
    items: CartItem[];
    count: number;
    totalPaise: number;
    ready: boolean;
    add: (item: Omit<CartItem, "qty">) => void;
    setQty: (id: string, qty: number) => void;
    remove: (id: string) => void;
    clear: () => void;
};

const STORAGE_KEY = "cart:v1";
const CartContext = createContext<CartContextValue | null>(null);

export function CartProvider({ children }: { children: React.ReactNode }) {
    const [items, setItems] = useState<CartItem[]>([]);
    const [ready, setReady] = useState(false);

    // Load from localStorage after mount (avoids hydration mismatch).
    useEffect(() => {
        try {
            const raw = localStorage.getItem(STORAGE_KEY);
            // eslint-disable-next-line react-hooks/set-state-in-effect -- one-time hydration from localStorage
            if (raw) setItems(JSON.parse(raw));
        } catch {
            /* ignore corrupt storage */
        }
        setReady(true);
    }, []);

    useEffect(() => {
        if (ready) localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
    }, [items, ready]);

    // Keep multiple tabs in sync.
    useEffect(() => {
        const onStorage = (e: StorageEvent) => {
            if (e.key === STORAGE_KEY && e.newValue) setItems(JSON.parse(e.newValue));
        };
        window.addEventListener("storage", onStorage);
        return () => window.removeEventListener("storage", onStorage);
    }, []);

    const add = useCallback((item: Omit<CartItem, "qty">) => {
        setItems((prev) =>
            prev.some((i) => i.id === item.id)
                ? prev.map((i) => (i.id === item.id ? { ...i, qty: i.qty + 1 } : i))
                : [...prev, { ...item, qty: 1 }],
        );
    }, []);

    const setQty = useCallback((id: string, qty: number) => {
        setItems((prev) =>
            qty <= 0 ? prev.filter((i) => i.id !== id) : prev.map((i) => (i.id === id ? { ...i, qty } : i)),
        );
    }, []);

    const remove = useCallback((id: string) => setItems((prev) => prev.filter((i) => i.id !== id)), []);
    const clear = useCallback(() => setItems([]), []);

    const value = useMemo<CartContextValue>(
        () => ({
            items,
            ready,
            count: items.reduce((n, i) => n + i.qty, 0),
            totalPaise: items.reduce((n, i) => n + i.qty * i.price_paise, 0),
            add,
            setQty,
            remove,
            clear,
        }),
        [items, ready, add, setQty, remove, clear],
    );

    return <CartContext.Provider value={value}>{children}</CartContext.Provider>;
}

export function useCart() {
    const ctx = useContext(CartContext);
    if (!ctx) throw new Error("useCart must be used inside CartProvider");
    return ctx;
}
