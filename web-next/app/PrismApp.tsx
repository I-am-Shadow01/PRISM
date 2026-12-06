'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import EventCard from './EventCard';
import Disclosure from './ui/Disclosure';
import PrefsBar from './ui/PrefsBar';
import Select from './ui/Select';
import { MOCK } from '@/lib/config';
import { SEEN_KEY, fingerprint } from '@/lib/format';
import { useI18n } from '@/lib/i18n';
import { buildMockFeed } from '@/lib/mock';
import type { Feed, Mode, PrismEvent } from '@/lib/types';

const BASE = process.env.NEXT_PUBLIC_BASE_PATH || '';
const BUDGETS = [3, 5, 10, 15];
const TIERS: Mode[] = ['brief', 'A', 'B', 'C', 'delta', 'all'];
const FRESHNESS = ['recent', 'stale', 'empty', 'unverified', 'unavailable'];

export default function PrismApp() {
  const { t, fmt } = useI18n();
  const [minutes, setMinutes] = useState(5);
  const [tier, setTier] = useState<Mode>('brief');
  const [data, setData] = useState<Feed | null>(null);
  const [loadFailed, setLoadFailed] = useState(false);
  const [updateFailed, setUpdateFailed] = useState(false);
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('');
  const [seen, setSeen] = useState<Record<string, string>>({});
  const [focused, setFocused] = useState<string | null>(null);
  const [snapshot, setSnapshot] = useState<string | null>(null);
  // Entry motion plays after a choice the reader made (first load, budget, tier, category),
  // never on typing or on a background refresh: the keyed wrapper remounts only on a choice.
  const [animKey, setAnimKey] = useState(0);
  const [animating, setAnimating] = useState(true);
  const [menuOpen, setMenuOpen] = useState(false); // the hamburger panel below 60rem; wide screens ignore it
  const railRef = useRef<HTMLElement>(null);

  const requestRef = useRef(0);
  const minutesRef = useRef(minutes);
  const dataRef = useRef<Feed | null>(null);
  minutesRef.current = minutes;
  dataRef.current = data;

  const refresh = useCallback(async () => {
    const current = ++requestRef.current;
    try {
      if (MOCK) {
        await new Promise((r) => setTimeout(r, 250)); // feel like a request, so loading states are visible
        if (current !== requestRef.current) return;
        setData(buildMockFeed(minutesRef.current)); setLoadFailed(false); setUpdateFailed(false);
        return;
      }
      const url = window.PRISM_STATIC
        ? BASE + '/api/feed-' + minutesRef.current + '.json'
        : BASE + '/api/feed?minutes=' + minutesRef.current;
      const r = await fetch(url);
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const feed = (await r.json()) as Feed;
      if (current !== requestRef.current) return;
      setData(feed); setLoadFailed(false); setUpdateFailed(false);
    } catch {
      if (current !== requestRef.current) return;
      if (!dataRef.current) setLoadFailed(true); else setUpdateFailed(true);
    }
  }, []);

  // First mount: read-state and the snapshot banner come from the browser, so they load in effects.
  useEffect(() => {
    try { setSeen(JSON.parse(localStorage.getItem(SEEN_KEY) || '{}') || {}); } catch { /* private mode */ }
    if (window.PRISM_STATIC) setSnapshot(window.PRISM_SNAPSHOT ?? '');
  }, []);

  useEffect(() => { void refresh(); }, [minutes, refresh]);

  // Revalidate active notices when their limit passes, pick up ordinary updates, and refresh on return.
  useEffect(() => {
    const alertTimer = setInterval(() => {
      const d = dataRef.current;
      if (!d || document.hidden) return;
      const now = Date.now();
      if (d.events.some((e) => e.sources.some((s) => s.alert?.state === 'active'
        && (now >= Date.parse(s.alert.expires ?? '') || now - Date.parse(s.alert.checked ?? '') > 1800000)))) void refresh();
    }, 30000);
    const refreshTimer = setInterval(() => { if (!document.hidden) void refresh(); }, 300000);
    const onVisible = () => { if (!document.hidden) void refresh(); };
    document.addEventListener('visibilitychange', onVisible);
    return () => { clearInterval(alertTimer); clearInterval(refreshTimer); document.removeEventListener('visibilitychange', onVisible); };
  }, [refresh]);

  // Close the menu on Escape, on a click outside the rail, and when the screen grows to the sidebar layout.
  useEffect(() => {
    if (!menuOpen) return;
    const onKey = (ev: KeyboardEvent) => { if (ev.key === 'Escape') { setMenuOpen(false); document.getElementById('menu-toggle')?.focus(); } };
    const onClick = (ev: MouseEvent) => { if (railRef.current && !railRef.current.contains(ev.target as Node)) setMenuOpen(false); };
    const wide = matchMedia('(min-width: 60rem)');
    const onWide = () => setMenuOpen(false);
    document.addEventListener('keydown', onKey); document.addEventListener('click', onClick); wide.addEventListener('change', onWide);
    return () => { document.removeEventListener('keydown', onKey); document.removeEventListener('click', onClick); wide.removeEventListener('change', onWide); };
  }, [menuOpen]);

  const hasData = data !== null;
  useEffect(() => {
    // Restart the window when the first data arrives too, so a slow first fetch still animates in.
    setAnimating(true);
    const t = setTimeout(() => setAnimating(false), 900);
    return () => clearTimeout(t);
  }, [animKey, hasData]);

  const categories = useMemo(
    () => Array.from(new Set((data?.events ?? []).flatMap((e) => e.categories || []))).sort((a, b) => a.localeCompare(b, 'th')),
    [data],
  );

  const events = useMemo(() => {
    if (!data) return [] as PrismEvent[];
    const all = data.events;
    let list = tier === 'brief' ? data.brief
      : tier === 'delta' ? all.filter((e) => e.fresh && seen[e.id] !== fingerprint(e))
      : all.filter((e) => tier === 'all' || e.tier === tier);
    const q = query.trim().toLocaleLowerCase('th');
    list = list.filter((e) => (!category || (e.categories || []).includes(category))
      && (!q || [e.title, ...(e.categories || []), ...e.sources.flatMap((s) => [s.title, s.publisher])].some((s) => s.toLocaleLowerCase('th').includes(q))));
    if (focused) {
      const item = list.find((e) => e.id === focused);
      if (item) list = [item, ...list.filter((e) => e.id !== focused)];
    }
    return list;
  }, [data, tier, seen, query, category, focused]);

  useEffect(() => {
    if (focused) document.getElementById('event-' + focused)?.scrollIntoView({ block: 'center' });
  }, [focused, events]);

  const choose = (next: { minutes?: number; tier?: Mode; category?: string }) => {
    setFocused(null); setMenuOpen(false); // choosing a time or a type is why the menu was opened, so show the result
    if (next.minutes !== undefined) { setMinutes(next.minutes); setTier('brief'); }
    if (next.tier !== undefined) setTier(next.tier);
    if (next.category !== undefined) setCategory(next.category);
    setAnimKey((k) => k + 1);
  };

  const markRead = (e: PrismEvent) => {
    setSeen((prev) => {
      const next = { ...prev, [e.id]: fingerprint(e) };
      try { localStorage.setItem(SEEN_KEY, JSON.stringify(next)); } catch { /* private mode */ }
      return next;
    });
  };

  const focusRelated = (id: string) => {
    setFocused(id); setTier('all'); setCategory(''); setQuery(''); setAnimKey((k) => k + 1);
  };

  const all = data?.events ?? [];
  const metrics: [string, number][] = data ? [
    [t('metric.headlines'), all.reduce((n, e) => n + e.sources.length, 0)],
    [t('metric.groups'), data.total],
    [t('metric.low'), all.filter((e) => e.tier === 'C').length],
  ] : [];
  const staticNote = snapshot !== null ? t('static.note', { t: snapshot }) : null;
  const fresh = updateFailed && data
    ? t('fresh.stale', { t: fmt(data.updated) })
    : data ? t('fresh', { t: fmt(data.updated), ok: data.sourceStatus.filter((s) => s.ok).length, all: data.sourceStatus.length })
    : t('loading');
  const readingCost = !data ? '' : tier === 'brief'
    ? t('cost.brief', { m: Math.ceil(events.reduce((n, e) => n + (e.costSeconds || 60), 0) / 60), n: events.length })
    : t('cost.other', { n: events.length });
  const sourceLabel = (s: Feed['sourceStatus'][number]) => {
    const d = Math.round((s.freshWindowHours || 72) / 24);
    return FRESHNESS.includes(s.freshness ?? '') ? t('src.' + s.freshness, { d }) : t('src.unknown');
  };

  return (
    <>
      <a className="skip" href="#main">{t('skip')}</a>
      <div className="app">
        <aside className="rail" ref={railRef} data-open={menuOpen ? '' : undefined} aria-label={t('rail.label')}>
          <header className="rail-brand">
            <a className="brand" href={BASE + '/'}>PRISM</a>
            <span className="quiet">Thailand Intelligence</span>
            <span className="prototype">{t('proto')}</span>
          </header>
          <button type="button" className="menu-toggle" id="menu-toggle" aria-expanded={menuOpen} aria-controls="rail-menu" onClick={() => setMenuOpen((o) => !o)}>
            <svg className="i-open" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16" /></svg>
            <svg className="i-close" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
            <span>{t('menu')}</span>
          </button>
          <div className="rail-menu" id="rail-menu">
          <PrefsBar />
          <section className="budget">
            <h2>{t('budget.title')}</h2>
            <p>{t('budget.hint')}</p>
            <div className="options" aria-label={t('budget.group')}>
              {BUDGETS.map((m) => (
                <button key={m} type="button" data-min={m} className={m === minutes ? 'active' : undefined} aria-pressed={m === minutes} onClick={() => choose({ minutes: m })}>{t('min', { n: m })}</button>
              ))}
            </div>
          </section>
          <nav aria-label={t('nav.label')}>
            {TIERS.map((key) => (
              <button key={key} type="button" data-tier={key} className={key === tier ? 'active' : undefined} aria-pressed={key === tier} onClick={() => choose({ tier: key })}>{t('tab.' + key)}</button>
            ))}
          </nav>
          </div>
        </aside>
        <main className="stage" id="main">
          <div className="shell">
            {MOCK && <div id="mock-note" className="notice mock-note" role="note">ข้อมูลจำลองสำหรับดูหน้าตาเท่านั้น ไม่ใช่ข่าวจริง ปิดได้ที่ NEXT_PUBLIC_PRISM_MOCK ในไฟล์ .env.development</div>}
            <div id="static-note" className="notice" hidden={!staticNote}>{staticNote}</div>
            <section className="intro">
              <div className="intro-main">
                <h1>{t('h1').split('\n').map((line, i) => <span key={i}>{i > 0 && <br />}{line}</span>)}</h1>
                <p className="lead">{t('lead')}</p>
                <div id="fresh" className={'quiet' + (updateFailed ? ' stale' : '')} role="status">{fresh}</div>
              </div>
            </section>
            <section className="metrics" id="metrics">
              {metrics.map(([label, value]) => <div className="metric" key={label}><strong>{String(value)}</strong><span>{label}</span></div>)}
            </section>
            <div className="toolbar">
              <label className="search-label" htmlFor="search">{t('search')}
                <input id="search" type="search" placeholder={t('search.ph')} value={query} onChange={(ev) => { setFocused(null); setQuery(ev.target.value); }} />
              </label>
              <Select id="category" label={t('category')} value={category} onChange={(v) => choose({ category: v })}
                options={[{ value: '', label: t('category.all') }, ...categories.map((c) => ({ value: c, label: c }))]} />
            </div>
            <div className="notice">{t('notice')}</div>
            <div className="feed-head"><h2 id="section-title">{t('mode.' + tier)}</h2><span id="reading-cost" className="quiet">{readingCost}</span></div>
            <section id="feed" aria-live="polite">
              {loadFailed && !data ? <p>{t('load.failed')}</p> : data && (
                <div key={animKey} className={animating ? 'enter-on' : undefined}>
                  {events.map((e) => <EventCard key={e.id} e={e} seenFp={seen[e.id]} onRead={markRead} onFocusRelated={focusRelated} />)}
                  <div className="end">{events.length ? t('end.done', { n: events.length }) : t('end.empty')}</div>
                </div>
              )}
            </section>
            <Disclosure className="source-panel" summary={t('sources.summary')}>
              <div id="sources">
                {(data?.sourceStatus ?? []).map((s, i) => (
                  <div className="source-row" key={s.publisher + i}>
                    <strong>{s.publisher}</strong>
                    <span className={s.ok ? 'quiet' : 'stale'}>{s.ok ? (s.empty ? t('src.okEmpty') : t('src.ok', { n: s.count ?? 0 })) : t('src.fail')}</span>
                    <span className="quiet">{sourceLabel(s)}</span>
                    <span className={s.releaseCleared ? 'quiet' : 'stale'}>{s.releaseCleared ? (s.license || t('src.openData')) : t('src.pending')}</span>
                    <span className="quiet">{s.checkAgeMinutes == null ? t('src.noCheck') : t('src.age', { n: s.checkAgeMinutes })}</span>
                    <span className="quiet">{typeof s.successRate === 'number' ? t('src.rate', { n: Math.round(s.successRate * 100) }) : t('src.noRate')}</span>
                    <span className="quiet">{t('src.published', { t: fmt(s.lastPublished) })}</span>
                  </div>
                ))}
              </div>
            </Disclosure>
            <footer>
              PRISM, information utility over engagement
              {/* Plain anchor on purpose: study.html is a static page in public/, not a Next route */}
              <a href={BASE + '/study.html'}>{t('footer.study')}</a>
            </footer>
          </div>
        </main>
      </div>
    </>
  );
}
