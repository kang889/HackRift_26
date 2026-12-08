import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  devIndicators: false, // Keeps the dev badge off demo screens.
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
};

export default nextConfig;
