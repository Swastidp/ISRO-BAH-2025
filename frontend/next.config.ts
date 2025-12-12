import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  reactCompiler: true,
  images: {
    unoptimized: true,
  },
  // For Vercel deployment - outputs directory structure
  output: 'standalone',
  // Exclude large files from serverless function bundles
  outputFileTracingExcludes: {
    '*': [
      './public/demo_detections/**/*',
      '../models/**/*',
    ],
  },
};

export default nextConfig;
