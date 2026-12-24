import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The port is 3100. To change it use start.ps1 -UiPort, which also tells the backend.
  cacheComponents: true,
  partialPrefetching: true,
};

export default nextConfig;
