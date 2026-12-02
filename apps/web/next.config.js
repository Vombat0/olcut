/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  images: {
    domains: ['localhost'],
  },
};

// BUILD_TARGET ortam değişkenine göre çıktı modunu seç
// BUILD_TARGET=hf -> static export (HF Space), aksi halde standalone (gelişim)
if (process.env.BUILD_TARGET === 'hf') {
  Object.assign(nextConfig, {
    output: 'export',
    assetPrefix: '/spaces/Vombat1/olcut',
    images: {
      unoptimized: true,
    },
    trailingSlash: true,
  });
}

module.exports = nextConfig;