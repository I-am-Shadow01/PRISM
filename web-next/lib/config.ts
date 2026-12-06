/**
 * THE MOCK SWITCH.
 *
 * Mock mode feeds the UI synthetic events so the screens can be designed with no data pipeline running.
 * It is controlled by exactly one line, in web-next/.env.development:
 *
 *     NEXT_PUBLIC_PRISM_MOCK=1      # on  (shows lib/mock.ts data and a visible "mock" banner)
 *     NEXT_PUBLIC_PRISM_MOCK=0      # off (real /api/feed through the dev proxy, or the exported api/*.json)
 *
 * Restart `npm run dev` after changing it. It is ignored in production builds, so mock data can never
 * reach the public demo.
 */
export const MOCK = process.env.NEXT_PUBLIC_PRISM_MOCK === '1' && process.env.NODE_ENV !== 'production';
