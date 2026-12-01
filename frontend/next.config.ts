import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone",
  turbopack: { root: process.cwd() },
  outputFileTracingRoot: process.cwd(),
  experimental: {
    turbopackFileSystemCacheForBuild: process.env.RHEINCOMPUTE_BUILD_CACHE !== "0",
  },
};

export default nextConfig;
