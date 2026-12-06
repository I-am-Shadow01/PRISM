// PRISM web, Next.js edition.
//
// Production builds are a static export (out/), because the public demo is a set of
// files on GitHub Pages and Vercel with no server. export_static.py can wrap that
// folder unchanged:  python export_static.py --web web-next/out --out site
//
// The host decides the base path: GitHub Pages serves under /PRISM, the Vercel
// mirror serves at /. Build once per host:  NEXT_PUBLIC_BASE_PATH=/PRISM npm run build
const isProd = process.env.NODE_ENV === 'production';
const basePath = process.env.NEXT_PUBLIC_BASE_PATH || '';

/** @type {import('next').NextConfig} */
const nextConfig = {
  agentRules: false, // do not let `next dev` write its own AGENTS.md next to the repo's
  experimental: { agentUpgrade: false },
  ...(isProd ? { output: 'export' } : {}),
  ...(basePath ? { basePath } : {}),
  trailingSlash: true,
  images: { unoptimized: true },
  // Rewrites cannot be combined with output: 'export', so the dev proxy to the
  // Python server (python serve.py, port 8769 by default) exists only in dev.
  ...(isProd
    ? {}
    : {
        async rewrites() {
          const origin = process.env.PRISM_API_ORIGIN || 'http://127.0.0.1:8769';
          return [{ source: '/api/:path*', destination: `${origin}/api/:path*` }];
        },
      }),
};

export default nextConfig;
