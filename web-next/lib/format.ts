import { translate, type Lang } from './t';
import type { PrismEvent } from './types';

export const SEEN_KEY = 'prism.read.v1'; // same key as web/app.js, so existing readers keep their marks

export function fmt(lang: Lang, s?: string | null, precision?: string): string {
  if (!s) return translate(lang, 'date.unknown');
  const d = new Date(s);
  if (Number.isNaN(+d)) return translate(lang, 'date.unknown');
  return d.toLocaleString(lang === 'en' ? 'en-GB' : 'th-TH', precision === 'day'
    ? { dateStyle: 'medium', timeZone: 'Asia/Bangkok' }
    : { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Bangkok' });
}

/** Only http(s) URLs become links; anything else renders as plain text. */
export function safeHref(url?: string): string | undefined {
  try {
    const u = new URL(url ?? '');
    return ['http:', 'https:'].includes(u.protocol) ? u.href : undefined;
  } catch { return undefined; }
}

export function fingerprint(e: PrismEvent): string {
  return e.sources.map((s) => [
    s.id, s.title, s.published, s.alert?.state, s.alert?.messageType, s.alert?.identifier,
    s.alert?.expires, s.alert?.checked, (s.revisions || []).map((r) => r.title).join('~'),
  ].join(':')).sort().join('|');
}
