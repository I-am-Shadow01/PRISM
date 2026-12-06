'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import EventCard from './EventCard';
import Disclosure from './ui/Disclosure';
import Select from './ui/Select';
import { MOCK } from '@/lib/config';
import { SEEN_KEY, fingerprint, fmt } from '@/lib/format';
import { buildMockFeed } from '@/lib/mock';
import type { Feed, Mode, PrismEvent } from '@/lib/types';

const BASE = process.env.NEXT_PUBLIC_BASE_PATH || '';
const BUDGETS = [3, 5, 10, 15];
const TIERS: [Mode, string][] = [
  ['brief', 'สรุปตามเวลา'], ['A', 'มีประโยชน์'], ['B', 'ข่าวทั่วไป'], ['C', 'ลดความสำคัญ'], ['delta', 'เปลี่ยนแปลง'], ['all', 'ทั้งหมด'],
];
const modeNames: Record<Mode, string> = {
  brief: 'สรุปสำหรับคุณ', A: 'ข้อมูลที่มีประโยชน์', B: 'ข่าวทั่วไป', C: 'ข่าวที่ลดความสำคัญ', delta: 'สิ่งที่เปลี่ยนแปลง', all: 'ข่าวทั้งหมด',
};
const sourceLabels = (s: Feed['sourceStatus'][number]) => {
  const days = Math.round((s.freshWindowHours || 72) / 24);
  return ({
    recent: 'มีข้อมูลภายใน ' + days + ' วัน', stale: 'เนื้อหาล่าสุดเกิน ' + days + ' วัน', empty: 'เชื่อมต่อได้ แต่ยังไม่มีรายการใหม่',
    unverified: 'ยังไม่ได้ตรวจสอบล่าสุด', unavailable: 'ไม่พร้อมใช้งาน',
  } as Record<string, string>)[s.freshness ?? ''] || 'ไม่ทราบสถานะ';
};

export default function PrismApp() {
  const [minutes, setMinutes] = useState(5);
  const [tier, setTier] = useState<Mode>('brief');
  const [data, setData] = useState<Feed | null>(null);
  const [loadFailed, setLoadFailed] = useState(false);
  const [updateFailed, setUpdateFailed] = useState(false);
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('');
  const [seen, setSeen] = useState<Record<string, string>>({});
  const [focused, setFocused] = useState<string | null>(null);
  const [staticNote, setStaticNote] = useState<string | null>(null);
  // Entry motion plays after a choice the reader made (first load, budget, tier, category),
  // never on typing or on a background refresh: the keyed wrapper remounts only on a choice.
  const [animKey, setAnimKey] = useState(0);
  const [animating, setAnimating] = useState(true);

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
    if (window.PRISM_STATIC) {
      setStaticNote('สแนปช็อตข้อมูล ณ ' + window.PRISM_SNAPSHOT + ' น. เวลาไทย, ไม่ใช่ฟีดสด, จัดทำเพื่อให้เปิดตรวจได้ทุกเวลา');
    }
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
    setFocused(null);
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
    ['พาดหัวในระบบ', all.reduce((n, e) => n + e.sources.length, 0)],
    ['กลุ่มข่าว', data.total],
    ['ข่าวที่ลดความสำคัญ', all.filter((e) => e.tier === 'C').length],
  ] : [];
  const fresh = updateFailed && data
    ? 'อัปเดตไม่สำเร็จ, กำลังแสดงข้อมูลล่าสุด ' + fmt(data.updated)
    : data ? 'ข้อมูลล่าสุด: ' + fmt(data.updated) + ', ' + data.sourceStatus.filter((s) => s.ok).length + '/' + data.sourceStatus.length + ' แหล่งเชื่อมต่อได้'
    : 'กำลังโหลดข้อมูล…';
  const readingCost = !data ? '' : tier === 'brief'
    ? 'ประมาณ ' + Math.ceil(events.reduce((n, e) => n + (e.costSeconds || 60), 0) / 60) + ' นาที, ' + events.length + ' กลุ่ม'
    : events.length + ' กลุ่มข่าว';

  return (
    <>
      <a className="skip" href="#main">ข้ามไปยังเนื้อหา</a>
      <div className="app">
        <aside className="rail" aria-label="เมนูหลัก">
          <header className="rail-brand">
            <a className="brand" href={BASE + '/'}>PRISM</a>
            <span className="quiet">Thailand Intelligence</span>
            <span className="prototype">ต้นแบบวิจัย</span>
          </header>
          <section className="budget">
            <h2>เวลาที่มีวันนี้</h2>
            <p>เลือกเวลาโดยประมาณสำหรับอ่านการ์ด ไม่รวมบทความต้นทาง</p>
            <div className="options" aria-label="เวลาอ่าน">
              {BUDGETS.map((m) => (
                <button key={m} type="button" data-min={m} className={m === minutes ? 'active' : undefined} aria-pressed={m === minutes} onClick={() => choose({ minutes: m })}>{m + ' นาที'}</button>
              ))}
            </div>
          </section>
          <nav aria-label="ประเภทข่าว">
            {TIERS.map(([key, label]) => (
              <button key={key} type="button" data-tier={key} className={key === tier ? 'active' : undefined} aria-pressed={key === tier} onClick={() => choose({ tier: key })}>{label}</button>
            ))}
          </nav>
        </aside>
        <main className="stage" id="main">
          <div className="shell">
            {MOCK && <div id="mock-note" className="notice mock-note" role="note">ข้อมูลจำลองสำหรับดูหน้าตาเท่านั้น ไม่ใช่ข่าวจริง ปิดได้ที่ NEXT_PUBLIC_PRISM_MOCK ในไฟล์ .env.development</div>}
            <div id="static-note" className="notice" hidden={!staticNote}>{staticNote}</div>
            <section className="intro">
              <div className="intro-main">
                <h1>รู้เรื่องสำคัญ<br />ในเวลาที่คุณเลือก</h1>
                <p className="lead">รับรู้สิ่งที่เกิดขึ้น เข้าใจที่มาของข้อมูล แล้วใช้เวลาที่เหลือกับสิ่งที่สำคัญสำหรับคุณ</p>
                <div id="fresh" className={'quiet' + (updateFailed ? ' stale' : '')} role="status">{fresh}</div>
              </div>
            </section>
            <section className="metrics" id="metrics">
              {metrics.map(([label, value]) => <div className="metric" key={label}><strong>{String(value)}</strong><span>{label}</span></div>)}
            </section>
            <div className="toolbar">
              <label className="search-label" htmlFor="search">ค้นหา
                <input id="search" type="search" placeholder="ชื่อเรื่อง แหล่งข่าว หรือประเด็น" value={query} onChange={(ev) => { setFocused(null); setQuery(ev.target.value); }} />
              </label>
              <Select id="category" label="หมวดข่าว" value={category} onChange={(v) => choose({ category: v })}
                options={[{ value: '', label: 'ทุกหมวด' }, ...categories.map((c) => ({ value: c, label: c }))]} />
            </div>
            <div className="notice">ระบบจัดกลุ่มและจำแนกจากพาดหัวด้วยโมเดลภาษา ประเด็นที่ไม่แน่ใจจะไม่ถูกกรองเป็นข่าวคุณค่าต่ำ เปิดดูต้นฉบับก่อนนำข้อมูลไปใช้</div>
            <div className="feed-head"><h2 id="section-title">{modeNames[tier]}</h2><span id="reading-cost" className="quiet">{readingCost}</span></div>
            <section id="feed" aria-live="polite">
              {loadFailed && !data ? <p>โหลดข้อมูลไม่สำเร็จ กรุณาลองใหม่</p> : data && (
                <div key={animKey} className={animating ? 'enter-on' : undefined}>
                  {events.map((e) => <EventCard key={e.id} e={e} seenFp={seen[e.id]} onRead={markRead} onFocusRelated={focusRelated} />)}
                  <div className="end">{events.length ? 'อ่านครบแล้ว, ' + events.length + ' กลุ่มข่าว' : 'ไม่มีข้อมูลในกลุ่มนี้'}</div>
                </div>
              )}
            </section>
            <Disclosure className="source-panel" summary="สถานะของแหล่งข้อมูลและความสด">
              <div id="sources">
                {(data?.sourceStatus ?? []).map((s, i) => (
                  <div className="source-row" key={s.publisher + i}>
                    <strong>{s.publisher}</strong>
                    <span className={s.ok ? 'quiet' : 'stale'}>{s.ok ? (s.empty ? 'เชื่อมต่อได้ แต่ยังไม่มีรายการ' : 'เชื่อมต่อสำเร็จ ' + s.count + ' รายการ') : 'เชื่อมต่อไม่ได้'}</span>
                    <span className="quiet">{sourceLabels(s)}</span>
                    <span className={s.releaseCleared ? 'quiet' : 'stale'}>{s.releaseCleared ? (s.license || 'ข้อมูลเปิด (Open Data Common)') : 'รอตรวจสิทธิ์การนำไปใช้'}</span>
                    <span className="quiet">{s.checkAgeMinutes == null ? 'ยังไม่มีเวลาตรวจ' : 'ตรวจล่าสุด ' + s.checkAgeMinutes + ' นาทีที่แล้ว'}</span>
                    <span className="quiet">{typeof s.successRate === 'number' ? 'อัตราสำเร็จ ' + Math.round(s.successRate * 100) + '%' : 'ยังไม่มีสถิติอัตราสำเร็จ'}</span>
                    <span className="quiet">{'เผยแพร่ล่าสุด ' + fmt(s.lastPublished)}</span>
                  </div>
                ))}
              </div>
            </Disclosure>
            <footer>
              PRISM, information utility over engagement
              {/* Plain anchor on purpose: study.html is a static page in public/, not a Next route */}
              <a href={BASE + '/study.html'}>ทดลองใช้งานและวัดผล</a>
            </footer>
          </div>
        </main>
      </div>
    </>
  );
}
