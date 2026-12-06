'use client';

import { useEffect, useState } from 'react';
import { useI18n } from '@/lib/i18n';
import { MODE_KEY } from '@/lib/t';

type Mode = 'system' | 'light' | 'dark';
const MODES: Mode[] = ['system', 'light', 'dark'];
const STEP: Record<Mode, Mode> = { system: 'light', light: 'dark', dark: 'system' };

// Same drawings as web/index.html: a screen, a sun, a moon.
const ICON: Record<Mode, React.ReactNode> = {
  system: <><rect x="3" y="4" width="18" height="12" rx="1.5" /><path d="M8 20h8M12 16v4" /></>,
  light: <><circle cx="12" cy="12" r="4" /><path d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8" /></>,
  dark: <path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" />,
};
const Icon = ({ mode }: { mode: Mode }) => <svg viewBox="0 0 24 24" aria-hidden="true">{ICON[mode]}</svg>;

/**
 * Colour mode and language, one component for the whole app. Wide screens get the three-way segment,
 * narrow ones a single button that steps through the modes (the stylesheet swaps them).
 */
export default function PrefsBar() {
  const { t, lang, setLang } = useI18n();
  const [mode, setModeState] = useState<Mode>('system');
  useEffect(() => {
    const m = document.documentElement.getAttribute('data-mode');
    if (m === 'light' || m === 'dark') setModeState(m);
  }, []);

  const setMode = (next: Mode) => {
    const root = document.documentElement;
    if (next === 'system') root.removeAttribute('data-mode'); else root.setAttribute('data-mode', next);
    try { if (next === 'system') localStorage.removeItem(MODE_KEY); else localStorage.setItem(MODE_KEY, next); } catch { /* private mode */ }
    setModeState(next);
  };
  const name = t('prefs.theme') + ': ' + t('theme.' + mode);
  const next = lang === 'th' ? 'en' : 'th';

  return (
    <div className="prefs">
      <div className="seg" role="group" aria-label={t('prefs.theme')}>
        {MODES.map((m) => (
          <button key={m} type="button" data-mode-set={m} className={m === mode ? 'active' : undefined} aria-pressed={m === mode}
            aria-label={t('theme.' + m)} title={t('theme.' + m)} onClick={() => setMode(m)}><Icon mode={m} /></button>
        ))}
      </div>
      <button type="button" id="mode-cycle" className="cycle" data-cur={mode} aria-label={name} title={name}
        onClick={() => setMode(STEP[mode])}>
        {MODES.map((m) => <svg key={m} data-icon={m} viewBox="0 0 24 24" aria-hidden="true">{ICON[m]}</svg>)}
      </button>
      {/* Names the language it switches to, in that language */}
      <button type="button" id="lang" className="lang" lang={next} onClick={() => setLang(next)}>{next === 'en' ? 'English' : 'ไทย'}</button>
    </div>
  );
}
