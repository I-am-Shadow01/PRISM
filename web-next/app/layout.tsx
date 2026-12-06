import type { Metadata } from 'next';
import Script from 'next/script';
import './globals.css';

const base = process.env.NEXT_PUBLIC_BASE_PATH || '';

export const metadata: Metadata = {
  title: 'PRISM · Thailand Intelligence',
  description: 'ต้นแบบวิจัยที่จัดกลุ่มพาดหัวข่าวไทยเป็นเหตุการณ์ และเลือกสิ่งที่ควรอ่านตามเวลาที่คุณมี',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="th">
      <body>
        {/* export_static.py rewrites this file to set PRISM_STATIC and the snapshot time */}
        <Script src={`${base}/static-config.js`} strategy="beforeInteractive" />
        {children}
      </body>
    </html>
  );
}
