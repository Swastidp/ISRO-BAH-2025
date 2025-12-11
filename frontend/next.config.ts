import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactCompiler: true,
  images: {
    unoptimized: true,
  },
  // For Vercel deployment - outputs directory structure
  output: 'standalone',
};

export default nextConfig;
