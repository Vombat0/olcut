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
    // HF Static Space, siteyi vombat1-olcut.static.hf.space KÖKÜNDE sunuyor
    // (hf.co/spaces/... sadece iframe sarmalayıcı) — assetPrefix GEREKSİZ,
    // yanlış prefix asset'leri hf.co köküne gönderip 404 aldırır.
    images: {
      unoptimized: true,
    },
    trailingSlash: true,
  });
}

module.exports = nextConfig;