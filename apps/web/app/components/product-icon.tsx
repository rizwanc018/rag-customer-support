import { productEmoji } from "@/lib/products";

const CUSTOM_ICONS: [RegExp, string][] = [
    [/hood/i, "/icons/hoodie.png"],
    [/formal.*shoe|shoe.*formal|oxford|derby/i, "/icons/formal-shoes.png"],
    [/bottle|flask|tumbler/i, "/icons/bottle.png"],
    [/jean|denim/i, "/icons/jeans.png"],
];

/** Renders a custom icon where we have one, else an emoji. Sizes with the parent's font-size. */
export function ProductIcon({ name, category }: { name: string; category: string | null }) {
    const src = CUSTOM_ICONS.find(([re]) => re.test(name))?.[1];
    if (src) {
        // eslint-disable-next-line @next/next/no-img-element
        return <img src={src} alt="" className="inline-block h-[1em] w-[1em] object-contain" />;
    }
    return <>{productEmoji(name, category)}</>;
}
