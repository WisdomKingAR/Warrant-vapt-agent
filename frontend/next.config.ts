import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Always bind to 3000. If 3000 is taken, kill the other process first.
  // CORS on the backend allows only localhost:3000 — do not change this port.
  cacheComponents: true,
  partialPrefetching: true,
};

export default nextConfig;
