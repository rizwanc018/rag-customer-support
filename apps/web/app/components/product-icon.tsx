import { productEmoji } from "@/lib/products";

/** [name pattern, image path, optional CSS object-position for photos that get cropped]. */
const CUSTOM_ICONS: [RegExp, string, string?][] = [
    [/hood/i, "/icons/fleece-hoodie.jpg", "center 35%"],
    [/formal.*shoe|shoe.*formal|oxford|derby/i, "/icons/formal-shoes.jpg"],
    [/bottle|flask|tumbler/i, "/icons/bottle.png"],
    [/jean|denim/i, "/icons/jeans.png"],
    [/puma.*flex.*runner/i, "/icons/puma-flex-runner.jpg"],
    [/nike|air\s*max/i, "/icons/nike-air-max.jpg"],
    [/adidas|ultraboost/i, "/icons/adidas-ultraboost.jpg"],
    [/backpack/i, "/icons/laptop-backpack.jpg", "center 25%"],
    [/dry-?fit/i, "/icons/womens-dry-fit-tshirt.jpg"],
    [/crew\s*neck/i, "/icons/mens-crew-neck-tshirt.jpg"],
];

/**
 * Renders a custom image where we have one, else an emoji.
 *
 * By default the image is icon-sized (1em square, sizes with the parent's font-size).
 * With `fill` it takes the full size of its parent: photos are cropped to cover it, and
 * transparent PNG icons are padded and fitted inside it. The parent must have a fixed size.
 */
export function ProductIcon({
    name,
    category,
    fill = false,
}: {
    name: string;
    category: string | null;
    fill?: boolean;
}) {
    const match = CUSTOM_ICONS.find(([re]) => re.test(name));
    if (!match) return <>{productEmoji(name, category)}</>;

    const [, src, position] = match;
    if (!fill) {
        return <img src={src} alt="" className="inline-block h-[1em] w-[1em] object-contain" />;
    }
    const isPhoto = !src.endsWith(".png");
    return (
        <img
            src={src}
            alt=""
            style={position ? { objectPosition: position } : undefined}
            className={`h-full w-full ${isPhoto ? "object-cover" : "object-contain p-6"}`}
        />
    );
}
