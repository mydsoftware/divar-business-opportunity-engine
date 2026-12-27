import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The local FastAPI server serves the exported files; Node.js is build-time only.
  output: "export",
  trailingSlash: true,
};

export default nextConfig;
