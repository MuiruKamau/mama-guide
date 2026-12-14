import type { NextConfig } from "next";

// The browser only ever talks to this website. The website passes /api/... on to Python,
// so no key and no backend address reaches her phone.
const backend = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

const config: NextConfig = {
  devIndicators: false,
  turbopack: { root: __dirname },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend}/:path*` }];
  },
};

export default config;
