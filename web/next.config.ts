import type { NextConfig } from "next";

// D-033: the site is plain static files (no server, no Vercel functions). Browsers load the live data straight
// from Hugging Face. On GitHub Pages the site lives under /aagahi, so the build sets NEXT_PUBLIC_BASE_PATH.
const basePath = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

const nextConfig: NextConfig = {
  output: "export",
  basePath,
  trailingSlash: true,
  images: { unoptimized: true },
  reactStrictMode: true,
  poweredByHeader: false,
};

export default nextConfig;
