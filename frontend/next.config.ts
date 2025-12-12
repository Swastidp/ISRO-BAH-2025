import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactCompiler: true,
  images: {
    unoptimized: true,
  },
  // For Vercel deployment - outputs directory structure
  output: 'standalone',
  // Exclude only models from serverless function bundles
  // Keep demo_detections so API routes can access them
  outputFileTracingExcludes: {
    '*': [
      '../models/**/*',
    ],
  },
};

export default nextConfig;
