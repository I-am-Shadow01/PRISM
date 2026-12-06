import type { Metadata } from 'next';
import Script from 'next/script';
import { I18nProvider } from '@/lib/i18n';
import './globals.css';

const base = process.env.NEXT_PUBLIC_BASE_PATH || '';

export const metadata: Metadata = {
  title: 'PRISM · Thailand Intelligence',
  description: 'ต้นแบบวิจัยที่จัดกลุ่มพาดหัวข่าวไทยเป็นเหตุการณ์ และเลือกสิ่งที่ควรอ่านตามเวลาที่คุณมี',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    // lang and data-mode are set by prefs.js before React hydrates, hence suppressHydrationWarning
    <html lang="th" data-i18n-page="" suppressHydrationWarning>
      <head>
        {/* Plain synchronous script: it must run before first paint so a saved dark mode never flashes light */}
        <script src={`${base}/prefs.js`} />
      </head>
      <body>
        {/* export_static.py rewrites this file to set PRISM_STATIC and the snapshot time */}
        <Script src={`${base}/static-config.js`} strategy="beforeInteractive" />
        <I18nProvider>{children}</I18nProvider>
      </body>
    </html>
  );
}
