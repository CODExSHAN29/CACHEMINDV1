/** @type {import('next').NextConfig} */
const nextConfig = {
  distDir: process.env.CACHEMIND_PREVIEW === "1" ? ".next-preview" : ".next",
  reactStrictMode: true,
  async rewrites() {
    const gateway = (process.env.CACHEMIND_GATEWAY_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
    return [
      { source: "/v1/:path*", destination: `${gateway}/v1/:path*` },
      { source: "/health/:path*", destination: `${gateway}/health/:path*` },
    ];
  },
};

export default nextConfig;
