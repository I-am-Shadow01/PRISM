import dict from './dict.json';

export type Lang = 'th' | 'en';
export const LANG_KEY = 'prism.lang.v1';
export const MODE_KEY = 'prism.mode.v1';

type Entry = string | string[];
const table = dict as Record<Lang, Record<string, Entry>>;

/** Look up a string; an array entry is [one, other] and `n` picks between them. */
export function translate(lang: Lang, key: string, vars?: Record<string, string | number>): string {
  let s: Entry = table[lang]?.[key] ?? table.th[key] ?? key;
  if (Array.isArray(s)) s = vars && vars.n === 1 ? s[0] : s[1];
  return vars ? s.replace(/\{(\w+)\}/g, (m, k: string) => (k in vars ? String(vars[k]) : m)) : s;
}
