import { supabase } from "@/lib/supabase/client";

export type Product = {
    id: string;
    name: string;
    description: string | null;
    category: string | null;
    price_paise: number;
    currency: string;
    attributes: Record<string, unknown>;
};

export async function getProducts(): Promise<Product[]> {
    const { data, error } = await supabase
        .from("products")
        .select("id, name, description, category, price_paise, currency, attributes")
        .eq("is_active", true)
        .order("name");

    if (error) throw new Error(`Failed to load products: ${error.message}`);
    return data ?? [];
}

export function formatPrice(paise: number, currency: string) {
    return new Intl.NumberFormat("en-IN", { style: "currency", currency, maximumFractionDigits: 0 }).format(
        paise / 100,
    );
}

const EMOJI: Record<string, string> = {
    footwear: "👟",
    clothing: "👕",
    apparel: "👕",
    accessories: "🥤",
    bags: "🎒",
};

export function categoryEmoji(category: string | null) {
    return EMOJI[(category ?? "").toLowerCase()] ?? "🛍️";
}

const NAME_EMOJI: [RegExp, string][] = [
    [/sneaker|shoe|boot|sandal|loafer|runner/i, "👟"],
    [/hood|sweatshirt|sweater|jacket|coat|fleece/i, "🧥"],
    [/\b(t-?shirt|tee|shirt|polo)s?\b/i, "👕"],
    [/jean|pant|trouser|\bshorts?\b/i, "👖"],
    [/dress/i, "👗"],
    [/\b(cap|hat)s?\b/i, "🧢"],
    [/sock/i, "🧦"],
    [/watch/i, "⌚"],
    [/sunglass|glasses/i, "🕶️"],
    [/backpack|bag|tote/i, "🎒"],
    [/wallet/i, "👛"],
    [/bottle|flask|tumbler|mug/i, "🥤"],
];

export function productEmoji(name: string, category: string | null) {
    return NAME_EMOJI.find(([re]) => re.test(name))?.[1] ?? categoryEmoji(category);
}
