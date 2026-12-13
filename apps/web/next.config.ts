import type { NextConfig } from "next";

const nextConfig: NextConfig = {
    compress: false,
    experimental: {
        agentFeedback: true,
    },
    cacheComponents: true,
    partialPrefetching: true,
    turbopack: {
        rules: {
            "*.css": {
                loaders: ["@tailwindcss/turbopack"],
                as: "*.css",
            },
        },
    },

    async rewrites() {
        const backendUrl = process.env.API_BACKEND_URL;

        if (!backendUrl) {
            throw new Error("API_BACKEND_URL is not configured");
        }

        return [
            {
                source: "/api/v1/:path*",
                destination: `${backendUrl}/api/v1/:path*`,
            },
        ];
    },
};

export default nextConfig;
