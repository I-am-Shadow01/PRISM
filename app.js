'use strict';

/* PRISM — ฉบับอ่านสั้น
 *
 * One static page, no framework. The server has already ranked and budgeted the
 * brief; this file only presents it, keeps the reader's place, and tells the
 * truth about how old the snapshot is. It never fetches a publisher.
 *
 * Elements the existing checks rely on are kept:
 *   .event              one story card (also a readable "story" in this edition)
 *   [data-min]          the 3/5/10/15 budget buttons, aria-pressed
 *   [data-tier]         brief / delta / all plus the secondary A/B/C keys
 *   #fresh              the freshness line, "กำลังโหลดข้อมูล…" and "อัปเดตไม่สำเร็จ"
 *   details.evidence    the provenance panel, with li > a and .citations
 *   details.source-panel + #sources .source-row
 *   window.refresh()    the poller calls this after a failed update
 */

const BUDGETS = [3, 5, 10, 15];
const fromLink = Number(new URLSearchParams(location.search).get('minutes'));
const STATE = {
  minutes: BUDGETS.includes(fromLink) ? fromLink : 3,
  pendingMinutes: null,
  failedMinutes: null,
  mode: 'brief',
  data: null,
  brief: [],
  query: '',
  category: '',
  tierFilter: '',
  read: {},          // id -> fingerprint the reader marked as read
  animate: true,
  stale: false,
  loadFailed: false,
  loading: true,
  request: 0,
  revealed: {},      // event id -> opened "หลักฐาน" panel
  focused: null,
};

const $ = (sel, root) => (root || document).querySelector(sel);
const $$ = (sel, root) => [...(root || document).querySelectorAll(sel)];
const t = (key, vars) => window.PRISM_I18N.t(key, vars);
const locale = () => (window.PRISM_I18N.lang === 'en' ? 'en-GB' : 'th-TH');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const fmtTime = (seconds) => {
  const s = Math.max(0, Math.round(seconds));
  return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
};
const READING_KEY = 'prism.read.v2';
const OLD_READING_KEY = 'prism.read.v1';

/* ---------------------------------------------------------------- helpers */
function el(tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function extLink(url, text, cls) {
  const a = el('a', undefined, cls);
  try {
    const u = new URL(url);
    if (u.protocol === 'http:' || u.protocol === 'https:') {
      a.href = u.href;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      a.append(el('span', text, 'ext-text'));
      // Non-breaking space keeps the arrow with the last word instead of stranding it.
      a.append(el('span', '\u00A0↗', 'ext-mark'));
      a.setAttribute('aria-label', text + ' (' + t('link.newTab') + ')');
    } else {
      a.textContent = text;
    }
  } catch {
    a.textContent = text;
  }
  return a;
}

function fmtDate(stamp, precision) {
  if (!stamp) return t('date.unknown');
  const d = new Date(stamp);
  if (Number.isNaN(+d)) return t('date.unknown');
  const options = precision === 'day'
    ? { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Asia/Bangkok' }
    : { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Bangkok' };
  return d.toLocaleString(locale(), options);
}

function fmtDay(stamp) {
  if (!stamp) return t('date.unknown');
  const d = new Date(stamp);
  if (Number.isNaN(+d)) return t('date.unknown');
  return d.toLocaleDateString(locale(), { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Asia/Bangkok' });
}

function relativeAge(stamp) {
  if (!stamp) return null;
  const ms = Date.now() - Date.parse(stamp);
  if (!Number.isFinite(ms)) return null;
  const mins = Math.round(ms / 60000);
  if (mins < 1) return t('age.now');
  if (mins < 60) return t('age.min', { n: mins });
  const hours = Math.round(mins / 60);
  if (hours < 24) return t('age.hour', { n: hours });
  return t('age.day', { n: Math.round(hours / 24) });
}

function fingerprint(event) {
  return event.sources.map((s) => [s.id, s.title, s.published, s.alert?.state, s.alert?.messageId,
    s.alert?.identifier, s.alert?.expires, s.alert?.checked,
    (s.revisions || []).map((r) => r.title).join('~')].join(':')).sort().join('|');
}

function isRead(event) {
  return STATE.read[event.id] === fingerprint(event);
}

function saveRead() {
  try { localStorage.setItem(READING_KEY, JSON.stringify(STATE.read)); } catch { /* private mode */ }
}

function loadRead() {
  try {
    const saved = localStorage.getItem(READING_KEY);
    const fresh = saved === null ? null : JSON.parse(saved);
    if (fresh && typeof fresh === 'object' && !Array.isArray(fresh)) { STATE.read = fresh; return; }
  } catch { /* ignore */ }
  try {
    const old = JSON.parse(localStorage.getItem(OLD_READING_KEY) || '{}');
    if (old && typeof old === 'object' && !Array.isArray(old)) { STATE.read = old; saveRead(); }
  } catch { /* private mode */ }
}

function announce(text) {
  const live = $('#live');
  if (live) live.textContent = text;
}

function publisherName(source) {
  return source.publisherName || source.publisher || t('source.unknown');
}

function hostOf(url) {
  try { return new URL(url).hostname.replace(/^www\./, ''); } catch { return ''; }
}

/* The evidence state is the API's own, never inferred here.
   scope: headline | forecast-issued | warning-issued | earthquake-observation */
function evidenceInfo(event) {
  const evidence = event.evidence || {};
  const state = evidence.status || 'unconfirmed';
  const scope = evidence.scope || 'headline';
  const key = { 'context-only': 'forecast', 'multiple-reports': 'multi', observation: 'observation',
    'primary-record': 'primary', 'estimates-differ': 'multi' }[state] || 'headline';
  return {
    state,
    scope,
    key,
    label: t('ev.' + key + '.label'),
    short: t('ev.' + key + '.short'),
    note: t('ev.' + key + '.note'),
    recordCount: Array.isArray(evidence.records) ? evidence.records.length : 0,
    leads: Number(evidence.citationLeadCount || 0),
    reports: Number(evidence.reportCount || 0),
    publishers: Number(evidence.reportPublisherCount || 0),
    ambiguous: Boolean(evidence.ambiguousMatch),
  };
}

/* ---------------------------------------------------------------- reading ticker
 * Once the reader is inside the edition, a slim fixed strip keeps three facts
 * on screen: how much of the brief is marked read, where the next unread story
 * is, and the way back to the budget. It only appears while a story is in view. */
let tickerObserver = null;

function focusStory(target) {
  if (!target) return;
  target.scrollIntoView({ block: 'start', behavior: reducedMotion.matches ? 'auto' : 'smooth' });
  target.focus({ preventScroll: true });
}

function jumpToUnread() {
  const next = filteredEvents().find(e => !isRead(e));
  focusStory(next ? document.getElementById('event-' + next.id) : $('#end-of-brief'));
}

function renderReadButton(events) {
  const button = $('#start-brief');
  if (!button) return;
  const left = events.filter(e => !isRead(e)).length;
  button.hidden = STATE.mode !== 'brief' || !events.length;
  button.textContent = left === 0 ? t('brief.done')
    : t(left === events.length ? 'brief.open' : 'brief.resume', { n: left });
}

function ensureTicker() {
  if ($('#ticker')) return;
  const bar = el('div', undefined, 'ticker');
  bar.id = 'ticker';
  bar.setAttribute('inert', '');
  const count = el('span', '', 'ticker-label');
  count.id = 'ticker-count';
  const track = el('div', undefined, 'ticker-bar');
  track.setAttribute('aria-hidden', 'true');
  const progress = el('span', '', 'ticker-counted');
  progress.id = 'ticker-counted';
  track.append(progress);
  const jump = el('button', '', 'ticker-next');
  jump.id = 'ticker-next';
  jump.type = 'button';
  jump.onclick = jumpToUnread;
  const edit = el('button', '', 'ticker-edit');
  edit.type = 'button';
  edit.onclick = () => {
    const options = $('.edition');
    options?.scrollIntoView({ block: 'start', behavior: reducedMotion.matches ? 'auto' : 'smooth' });
    requestAnimationFrame(() => $('.budget-options [data-min="' + STATE.minutes + '"]')?.focus({ preventScroll: true }));
  };
  bar.append(count, track, jump, edit);
  document.body.append(bar);
  const sentinel = el('div');
  sentinel.id = 'stories-begin';
  sentinel.setAttribute('aria-hidden', 'true');
  const feed = $('#feed');
  feed?.before(sentinel);
  // The strip is for reading position, so it only appears once stories scroll under the masthead.
  // The strip belongs to reading, not to choosing: it appears only after the first
  // story row has scrolled up past the masthead.
  tickerObserver = new IntersectionObserver((entries) => {
    if (!$('#ticker')) return;
    const entry = entries[0];
    const scrolledPast = entry.boundingClientRect.top < 0 && !entry.isIntersecting;
    bar.toggleAttribute('data-show', scrolledPast);
    document.body.classList.toggle('has-ticker', scrolledPast);
    // Keep the resting controls out of the tab order while the strip is off-screen.
    bar.toggleAttribute('inert', !scrolledPast);
  }, { threshold: 0 });
  tickerObserver.observe(sentinel);
}

function updateTicker() {
  const bar = $('#ticker');
  if (!bar) return;
  const events = filteredEvents();
  const read = events.filter(isRead).length;
  const next = events.find((e) => !isRead(e));
  $('#ticker-count').textContent = t('ticker.progress', { done: read, n: events.length });
  const counted = $('#ticker-counted');
  if (counted) counted.style.width = (events.length ? (read / events.length) * 100 : 0) + '%';
  const jump = $('#ticker-next');
  if (jump) {
    const label = !events.length ? t('ticker.empty')
      : next ? t('ticker.next', { t: next.title }) : t('ticker.finished');
    jump.textContent = label;
    jump.disabled = !events.length;
    jump.toggleAttribute('data-done', Boolean(events.length && !next));
    jump.setAttribute('aria-label', label);
  }
  const edit = bar.querySelector('.ticker-edit');
  if (edit) edit.textContent = t('ticker.edit', { n: STATE.minutes });
  const label = bar.querySelector('.ticker-label');
  if (label) label.textContent = t('ticker.progress', { done: read, n: events.length });
}

/* ---------------------------------------------------------------- fetching */
async function fetchFeed(fresh, requested = STATE.pendingMinutes || STATE.minutes) {
  const current = ++STATE.request;
  let url = window.PRISM_STATIC
    ? 'api/feed-' + requested + '.json'
    : '/api/feed?minutes=' + requested;
  if (fresh) url += (url.includes('?') ? '&' : '?') + 't=' + Date.now();
  try {
    const response = await fetch(url, { cache: fresh ? 'no-store' : 'default' });
    if (!response.ok) throw new Error('HTTP ' + response.status);
    const feed = await response.json();
    if (current !== STATE.request) return;
    if (!feed || !Array.isArray(feed.events) || !Array.isArray(feed.brief)) {
      throw new Error('malformed feed');
    }
    if (feed.selectedMinutes != null && Number(feed.selectedMinutes) !== requested) {
      throw new Error('wrong reading budget');
    }
    const changing = STATE.pendingMinutes !== null;
    STATE.minutes = requested;
    STATE.pendingMinutes = null;
    STATE.failedMinutes = null;
    applyFeed(feed);
    if (changing) {
      try {
        const url = new URL(location.href);
        url.searchParams.set('minutes', String(requested));
        history.replaceState(null, '', url);
      } catch { /* current data still usable */ }
    }
    STATE.stale = false;
    STATE.loadFailed = false;
    STATE.loading = false;
    render();
    announce(t('a11y.loaded', { n: feed.brief.length, m: STATE.minutes }));
  } catch (error) {
    if (current !== STATE.request) return;
    STATE.loading = false;
    if (STATE.pendingMinutes !== null) {
      STATE.failedMinutes = requested;
      STATE.pendingMinutes = null;
    }
    if (!STATE.data) {
      STATE.loadFailed = true;
      render();
      return;
    }
    // Keep the last readable snapshot; say it is the old one and how old.
    STATE.stale = true;
    render();
    announce(t('fresh.stale', { t: fmtDate(STATE.data.updated) }));
  }
}

function applyFeed(feed) {
  STATE.data = feed;
  STATE.brief = feed.brief;
  rebuildCategories();
}

function rebuildCategories() {
  const select = $('#category');
  if (!select || !STATE.data) return;
  const current = STATE.category;
  select.replaceChildren(el('option', t('category.all')));
  select.firstChild.value = '';
  const categories = [...new Set(STATE.data.events.flatMap((e) => e.categories || []))]
    .sort((a, b) => a.localeCompare(b, 'th'));
  for (const category of categories) {
    const option = el('option', category);
    option.value = category;
    select.append(option);
  }
  select.value = categories.includes(current) ? current : '';
  if (select.value !== current) STATE.category = select.value;
}

/* ---------------------------------------------------------------- selection */
function visibleEvents() {
  if (!STATE.data) return [];
  const all = STATE.data.events;
  switch (STATE.mode) {
    case 'brief': return STATE.brief;
    case 'delta': return all.filter((e) => e.fresh && !isRead(e));
    case 'A': case 'B': case 'C': return all.filter((e) => e.tier === STATE.mode);
    default: return all;
  }
}

function filteredEvents() {
  let events = visibleEvents();
  if (STATE.category) events = events.filter((e) => (e.categories || []).includes(STATE.category));
  if (STATE.query) {
    const q = STATE.query.toLocaleLowerCase('th');
    events = events.filter((e) => [e.title, ...(e.categories || []),
      ...e.sources.flatMap((s) => [s.title, s.publisher, s.publisherName, s.summary])]
      .filter(Boolean).some((value) => String(value).toLocaleLowerCase('th').includes(q)));
  }
  if (STATE.focused) {
    const item = events.find((e) => e.id === STATE.focused);
    if (item) events = [item, ...events.filter((e) => e.id !== STATE.focused)];
  }
  return events;
}

/* ---------------------------------------------------------------- rendering */
function renderStatus() {
  const line = $('#fresh');
  const note = $('#static-note');
  if (!line) return;
  line.classList.toggle('is-warn', Boolean(STATE.stale));
  line.classList.toggle('is-loading', !STATE.data && !STATE.loadFailed);
  if (!STATE.data) {
    line.textContent = STATE.loadFailed ? t('load.failed') : t('loading');
  } else if (STATE.stale) {
    line.textContent = t('fresh.stale', { t: fmtDate(STATE.data.updated) });
  } else {
    const ok = STATE.data.sourceStatus.filter((s) => s.ok).length;
    line.textContent = t('fresh', { t: fmtDate(STATE.data.updated), ok, all: STATE.data.sourceStatus.length });
  }
  if (note) {
    if (window.PRISM_STATIC && window.PRISM_SNAPSHOT) {
      const age = window.PRISM_SNAPSHOT_ISO ? relativeAge(window.PRISM_SNAPSHOT_ISO) : null;
      note.hidden = false;
      note.textContent = t('static.note', { t: window.PRISM_SNAPSHOT, age: age || '' });
    } else {
      note.hidden = true;
    }
  }
}

function renderIntro() {
  const count = $('#dateline-count');
  const day = $('#dateline-day');
  if (day) day.textContent = STATE.data?.updated ? fmtDay(STATE.data.updated) : t('dateline.today');
  if (!count) return;
  if (!STATE.data) { count.textContent = '—'; return; }
  const all = STATE.data.events;
  const fresh = all.filter((e) => e.fresh).length;
  count.textContent = t('dateline.count', { fresh, all: all.length });
}

function renderBudgetSummary(events) {
  const node = $('#budget-summary');
  if (!node) return;
  if (!STATE.data) {
    node.textContent = STATE.loadFailed ? t('load.failed') : t('budget.loading');
    return;
  }
  if (STATE.pendingMinutes || STATE.failedMinutes) {
    node.textContent = t(STATE.pendingMinutes ? 'brief.wait' : 'brief.miss', {
      n: STATE.pendingMinutes || STATE.failedMinutes, current: STATE.minutes,
    });
    return;
  }
  const seconds = events.reduce((n, e) => n + (e.costSeconds || 60), 0);
  const budget = STATE.minutes * 60;
  node.replaceChildren();
  if (STATE.mode === 'brief') {
    node.append(document.createTextNode(t('budget.picked', {
      n: events.length, m: fmtTime(seconds), cap: fmtTime(budget),
    })));
  } else {
    node.append(document.createTextNode(t('budget.pickedOther', { n: events.length })));
  }
}

function renderMeter(events) {
  const budget = STATE.minutes * 60;
  const allocated = STATE.mode === 'brief'
    ? events.reduce((n, e) => n + (e.costSeconds || 60), 0)
    : events.reduce((n, e) => n + (e.costSeconds || 60), 0);
  const read = events.filter(isRead).reduce((n, e) => n + (e.costSeconds || 60), 0);
  const used = STATE.mode === 'brief' ? allocated : Math.min(read, budget);
  const set = (id, text) => { const node = $(id); if (node) node.textContent = text; };
  set('#meter-budget', fmtTime(budget));
  set('#meter-used', fmtTime(used));
  $('#meter-used')?.classList.toggle('is-empty', used === 0);
  $('#meter-budget')?.closest('.meter')?.toggleAttribute('data-empty', events.length === 0);
  set('#meter-left', t('meter.left', { t: fmtTime(Math.max(0, budget - used)) }));
  set('#meter-count', t('meter.count', { n: events.length }));
  const fill = $('#meter-fill');
  const rest = $('#meter-rest');
  if (fill) fill.style.width = Math.min(100, (allocated / budget) * 100).toFixed(2) + '%';
  if (rest) rest.style.width = Math.min(100, (read / budget) * 100).toFixed(2) + '%';
  const cost = $('#reading-cost');
  if (cost) {
    cost.textContent = STATE.mode === 'brief'
      ? t('cost.brief', { m: fmtTime(allocated), n: events.length })
      : t('cost.other', { n: events.length });
  }
  const progress = $('#read-progress');
  if (progress) {
    const done = events.filter(isRead).length;
    progress.textContent = done ? t('progress.read', { done, n: events.length }) : '';
    progress.hidden = !done;
  }
}

function typeChip(tier) {
  return el('span', t('tier.' + tier), 'chip tier-' + tier);
}

function sourceRoleLabel(role) {
  return t('role.' + (['discovery', 'context', 'observation', 'primary'].includes(role) ? role : 'discovery'));
}

function citationBlock(source) {
  const citations = Array.isArray(source.citations) ? source.citations.filter((c) => c && c.url) : [];
  if (!citations.length) return null;
  const box = el('div', undefined, 'citations');
  box.append(el('strong', t('cite.title')));
  box.append(el('div', t('cite.lead'), 'lead-note'));
  citations.slice(0, 3).forEach((citation) => {
    const label = (citation.publisher ? citation.publisher + ' — ' : '') + citation.title;
    box.append(extLink(citation.url, label));
  });
  return box;
}

function licenceLine(source) {
  if (!source.license) return null;
  const p = el('p', undefined, 'licence');
  p.append(document.createTextNode(t('licence.a', { p: publisherName(source) })));
  if (source.licenseUrl) p.append(extLink(source.licenseUrl, source.license));
  else p.append(document.createTextNode(source.license));
  p.append(document.createTextNode(t('licence.b')));
  return p;
}

function sourceItem(source) {
  const item = el('li');
  const link = extLink(source.url, source.title, 'src-link');
  const meta = el('div', undefined, 'src-meta');
  meta.append(document.createTextNode(fmtDate(source.published, source.datePrecision)));
  const role = el('span', sourceRoleLabel(source.evidenceRole), 'src-role');
  meta.append(document.createTextNode(' · '));
  meta.append(role);
  item.append(link, meta);
  if (source.summary && source.summary !== source.title) {
    item.append(el('p', source.summary, 'summary-text'));
  }
  const citations = citationBlock(source);
  if (citations) item.append(citations);
  const licence = licenceLine(source);
  if (licence) item.append(licence);
  if (source.alert) {
    const alert = el('div', undefined, 'mini-alert');
    alert.append(el('strong', t('alert.title')));
    if (source.alert.messageType || source.alert.state) {
      alert.append(el('span', t('alert.status', {
        s: t('alert.' + (['active', 'expired', 'unknown', 'scheduled', 'inactive'].includes(source.alert.state) ? source.alert.state : 'other')),
        t: fmtDate(source.alert.expires),
      })));
    }
    if (source.alert.areas?.length) alert.append(el('span', t('alert.areas', { a: source.alert.areas.join(', ') })));
    item.append(alert);
  }
  if (source.revisions?.length) {
    const history = el('details', undefined, 'history');
    history.append(el('summary', t('card.history')));
    for (const revision of source.revisions) history.append(el('p', fmtDate(revision.observed) + ' — ' + revision.title));
    item.append(history);
  }
  return item;
}

function primarySource(event) {
  return event.sources.find(s => s.id === event.evidence?.anchorArticleId) || event.sources[0];
}

function titleLink(event) {
  const primary = primarySource(event);
  const h = el('h3', undefined, 'story-title');
  if (primary?.url) {
    const link = extLink(primary.url, event.title);
    h.append(link);
  } else {
    h.textContent = event.title;
  }
  return h;
}

function storyCard(event, index, cumulative) {
  const info = evidenceInfo(event);
  const read = isRead(event);
  const article = el('article', undefined, 'story event' + (read ? ' is-read' : ''));
  article.id = 'event-' + event.id;
  article.tabIndex = -1;

  /* The rail: where this story sits in the edition and what it costs. */
  const rail = el('div', undefined, 'story-rail');
  rail.append(el('span', String(index + 1).padStart(2, '0'), 'story-no'));
  rail.append(el('span', t('card.costShort', { n: event.costSeconds || 60 }), 'story-cost'));
  if (STATE.mode === 'brief') rail.append(el('span', t('card.cum', { t: fmtTime(cumulative) }), 'story-cum'));
  article.append(rail);

  const body = el('div', undefined, 'story-body');

  /* A verified warning, if the source says one is in force. */
  const active = event.sources.find((s) => s.alert && s.alert.state === 'active');
  if (active) {
    const alert = el('div', undefined, 'mini-alert');
    alert.append(el('strong', t('alert.title')));
    alert.append(el('span', t('alert.valid', { t: fmtDate(active.alert.expires) })));
    if (active.alert.areas?.length) alert.append(el('span', t('alert.areas', { a: active.alert.areas.join(', ') })));
    body.append(alert);
  }

  /* Meta: tier, when it was published, freshness, unread mark. */
  const meta = el('div', undefined, 'story-meta');
  if (STATE.mode !== 'brief' || event.tier !== 'A') meta.append(typeChip(event.tier));
  meta.append(el('span', fmtDate(event.published, event.datePrecision)));
  if (!event.fresh) meta.append(el('span', t('card.stale'), 'flag-stale'));
  if (STATE.read[event.id] && !read) meta.append(el('span', t('card.updated'), 'flag-new'));
  body.append(meta);

  body.append(titleLink(event));

  /* A one-line gist, only when the source itself supplied a summary. */
  const primary = primarySource(event);
  if (primary?.summary && primary.summary !== primary.title) {
    const summary = el('p', undefined, 'story-summary');
    summary.textContent = primary.summary;
    summary.append(el('small', t('card.summaryCredit', { p: publisherName(primary) })));
    body.append(summary);
  }

  /* What the source actually supports — always visible, never a badge alone. */
  const evidence = el('div', undefined, 'ev-line');
  evidence.dataset.state = info.state;
  const evLabel = el('span', info.label, 'ev-label');
  evidence.append(evLabel);
  evidence.append(el('span', info.short, 'ev-note'));
  body.append(evidence);

  /* Actions: the primary source is the most important link on the card. */
  const actions = el('div', undefined, 'story-actions actions');
  if (primary?.url) {
    const label = t('card.openSource', { p: publisherName(primary) });
    const link = el('a', undefined, 'src-primary');
    try {
      const u = new URL(primary.url);
      if (u.protocol === 'https:' || u.protocol === 'http:') {
        link.href = u.href;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
      }
    } catch { /* no link */ }
    link.append(el('span', label, 'src-label'));
    link.append(el('span', ' ↗', 'arrow'));
    link.setAttribute('aria-label', t('card.openSource.a11y', { p: publisherName(primary), h: hostOf(primary.url) }));
    if (link.hasAttribute('href')) actions.append(link);
  }
  const toggle = el('button', read ? t('card.read') : t('card.markRead'), 'read-toggle');
  toggle.type = 'button';
  toggle.setAttribute('aria-pressed', String(read));
  toggle.onclick = () => {
    const next = { ...STATE.read };
    if (isRead(event)) delete next[event.id];
    else next[event.id] = fingerprint(event);
    STATE.read = next;
    saveRead();
    render();
    const updated = document.getElementById(article.id)?.querySelector('.read-toggle');
    if (updated) updated.focus({ preventScroll: true });
    else jumpToUnread();
    announce(isRead(event) ? t('a11y.markedRead') : t('a11y.markedUnread'));
  };
  actions.append(toggle);

  /* Everything else lives behind one honest disclosure. */
  const more = el('details', undefined, 'story-more evidence');
  more.open = Boolean(STATE.revealed[event.id]);
  const dossier = window.PrismEventEvidence?.render(event, window.PRISM_I18N.lang);
  const summary = el('summary', dossier
    ? (window.PRISM_I18N.lang === 'th' ? 'เทียบข้อมูลและดูที่มา' : 'Compare reports and evidence')
    : t('card.evidence'));
  more.append(summary);
  more.addEventListener('toggle', () => { STATE.revealed[event.id] = more.open; });
  const detail = el('div', undefined, 'story-detail');
  if (dossier) detail.append(dossier);
  detail.append(el('p', t('card.reason', { r: event.reason }), 'reason'));
  const scopeNote = el('p', undefined, 'scope-note');
  scopeNote.append(el('strong', t('card.scopeLabel')));
  scopeNote.append(document.createTextNode(t('card.scope', { scope: t('scope.' + info.scope) })));
  detail.append(scopeNote);
  // The API ships a display-ready note (noteTh); it is the first quiet line in
  // the panel, so the honest wording is the one readers actually meet.
  const noteText = window.PRISM_I18N.lang === 'th' && event.evidence?.noteTh ? event.evidence.noteTh : info.note;
  detail.append(el('p', noteText, 'quiet scope-note is-status'));
  if (info.reports > 1) detail.append(el('p', t('card.reportCoverage', { n: info.reports, p: info.publishers }), 'scope-note'));
  if (info.leads) detail.append(el('p', t('card.leads', { n: info.leads }), 'scope-note is-lead'));
  const list = el('ol', undefined, 'src-list');
  for (const source of event.sources) list.append(sourceItem(source));
  const figure = el('figure', undefined, 'src-figure');
  const caption = el('figcaption', t('card.sourcesHeading', { n: event.sources.length }), 'src-cap');
  figure.append(caption, list);
  detail.append(figure);
  detail.append(el('p', t('card.evidenceNote'), 'quiet'));
  if (event.related?.length) {
    const related = el('div', undefined, 'related');
    related.append(el('strong', t('card.related', { n: event.related.length })));
    for (const item of event.related) {
      const button = el('button', item.title, 'related-link');
      button.type = 'button';
      button.onclick = () => {
        STATE.focused = item.id;
        STATE.mode = 'all';
        STATE.category = '';
        STATE.query = '';
        const search = $('#search');
        if (search) search.value = '';
        const select = $('#category');
        if (select) select.value = '';
        render();
        document.getElementById('event-' + item.id)?.scrollIntoView({ block: 'center' });
      };
      related.append(button);
    }
    related.append(el('p', t('card.relatedNote'), 'quiet'));
    detail.append(related);
  }
  more.append(detail);
  actions.append(more);
  body.append(actions);

  article.append(body);
  return article;
}

function stateBlock(kind, title, body, actions) {
  const box = el('section', undefined, 'state' + (kind === 'error' ? ' is-error' : ''));
  box.append(el('h2', title));
  box.append(el('p', body));
  if (actions?.length) {
    const row = el('div', undefined, 'state-actions');
    for (const action of actions) row.append(action);
    box.append(row);
  }
  return box;
}

function actionButton(label, handler, cls) {
  const button = el('button', label, cls);
  button.type = 'button';
  button.onclick = handler;
  return button;
}

function emptyState() {
  if (STATE.loadFailed && !STATE.data) {
    const retry = actionButton(t('action.retry'), () => fetchFeed(true));
    const study = el('a', t('footer.study'));
    study.href = 'study.html';
    return stateBlock('error', t('state.failed.title'), t('state.failed.body'), [retry, study]);
  }
  if (!STATE.data) return null;
  if (STATE.mode === 'C') {
    return stateBlock('empty', t('state.C.title'), t('state.C.body'),
      [actionButton(t('action.showAll'), () => {
        STATE.query = ''; STATE.category = '';
        const search = $('#search'); if (search) search.value = '';
        const category = $('#category'); if (category) category.value = '';
        choose({ mode: 'all' });
      })]);
  }
  if (STATE.query || STATE.category || STATE.tierFilter) {
    return stateBlock('empty', t('state.filtered.title'), t('state.filtered.body'),
      [actionButton(t('action.clearFilters'), () => {
        STATE.query = ''; STATE.category = ''; STATE.tierFilter = '';
        $('#search').value = ''; $('#category').value = '';
        render();
      })]);
  }
  if (STATE.mode === 'delta') {
    return stateBlock('empty', t('state.noDelta.title'), t('state.noDelta.body'),
      [actionButton(t('action.showBrief'), () => choose({ mode: 'brief' }))]);
  }
  return stateBlock('empty', t('state.empty.title'), t('state.empty.body'),
    [actionButton(t('action.retry'), () => fetchFeed(true))]);
}

function endCap(events) {
  const section = el('section', undefined, 'endcap');
  section.id = 'end-of-brief';
  section.tabIndex = -1;
  section.append(el('p', t('end.kicker'), 'end-kicker'));
  section.append(el('h2', t('end.title')));
  const spent = events.reduce((n, e) => n + (e.costSeconds || 60), 0);
  const read = events.filter(isRead).length;
  section.append(el('p', events.length ? t('end.line', {
    n: events.length, m: fmtTime(spent), done: read,
  }) : t('end.lineEmpty'), 'end-line'));

  const actions = el('div', undefined, 'end-actions');
  const nextBudget = [3, 5, 10, 15].find((m) => m > STATE.minutes);
  if (nextBudget && STATE.mode === 'brief') {
    actions.append(actionButton(t('end.more', { n: nextBudget }), () => choose({ minutes: nextBudget }), 'primary'));
  }
  const restart = actionButton(t('end.restart'), () => {
    $('.edition')?.scrollIntoView({ behavior: reducedMotion.matches ? 'auto' : 'smooth' });
    requestAnimationFrame(() => $('.budget-options [data-min="' + STATE.minutes + '"]')?.focus({ preventScroll: true }));
  });
  actions.append(restart);
  const sources = el('a', t('end.sources'));
  sources.href = '#sources-panel';
  sources.addEventListener('click', () => {
    const panel = $('#sources-panel');
    if (panel) { panel.open = true; panel.scrollIntoView({ behavior: reducedMotion.matches ? 'auto' : 'smooth' }); }
  });
  actions.append(sources);
  section.append(actions);
  section.append(el('p', t('end.mark'), 'end-mark'));
  return section;
}

function renderFeed(events) {
  const feed = $('#feed');
  if (!feed) return;
  feed.replaceChildren();
  feed.setAttribute('aria-busy', String(!STATE.data && !STATE.loadFailed));
  if (!events.length) {
    const empty = emptyState();
    if (empty) feed.append(empty);
    // A real empty read is still reachable by keyboard; a failed load is not an ending.
    if (STATE.data) {
      const cap = endCap([]);
      cap.classList.add('is-empty');
      cap.querySelector('.end-actions')?.remove();
      feed.append(cap);
    }
  } else {
    let running = 0;
    events.forEach((event, index) => {
      running += event.costSeconds || 60;
      feed.append(storyCard(event, index, running));
    });
    feed.append(endCap(events));
  }
  if (STATE.animate) {
    feed.classList.remove('animate');
    if (!reducedMotion.matches) {
      void feed.offsetWidth;
      feed.classList.add('animate');
    }
    STATE.animate = false;
  } else {
    feed.classList.remove('animate');
  }
}

function renderSourcePanel() {
  const list = $('#sources');
  if (!list) return;
  list.replaceChildren();
  if (!STATE.data) return;
  for (const source of STATE.data.sourceStatus) {
    const row = el('div', undefined, 'source-row');
    const head = el('div');
    head.append(el('div', source.publisher, 's-pub'));
    head.append(el('div', sourceRoleLabel(source.evidenceRole), 's-role'));
    row.append(head);
    const status = el('div', source.ok ? (source.empty ? t('src.okEmpty') : t('src.ok', { n: source.count || 0 })) : t('src.fail'),
      's-status' + (source.ok ? '' : ' bad'));
    row.append(status);
    const meta = el('div', undefined, 's-meta');
    const windowDays = Math.round((source.freshWindowHours || 72) / 24);
    meta.append(el('span', t('src.freshness.' + (['recent', 'stale', 'empty', 'unverified', 'unavailable'].includes(source.freshness) ? source.freshness : 'unknown'), { d: windowDays })));
    if (source.license) {
      if (source.licenseUrl) meta.append(extLink(source.licenseUrl, source.license));
      else meta.append(el('span', source.license));
    }
    meta.append(el('span', t('src.age', { n: source.checkAgeMinutes == null ? '–' : source.checkAgeMinutes })));
    meta.append(el('span', t('src.published', { t: fmtDate(source.lastPublished) })));
    const host = hostOf(source.id ? '' : '');
    if (source.page) meta.append(el('span', source.page));
    row.append(meta);
    list.append(row);
  }
}

function renderTitle() {
  const idByMode = { brief: 'mode.brief', delta: 'mode.delta', all: 'mode.all', A: 'mode.A', B: 'mode.B', C: 'mode.C' };
  const title = $('#section-title');
  if (title) title.textContent = t(idByMode[STATE.mode] || 'mode.brief');
}

function syncPressed() {
  $$('[data-min]').forEach((button) => {
    const on = Number(button.dataset.min) === STATE.minutes;
    button.classList.toggle('active', on);
    button.setAttribute('aria-pressed', String(on));
  });
  $$('[data-tier]').forEach((button) => {
    const on = button.dataset.tier === STATE.mode;
    button.classList.toggle('active', on);
    button.setAttribute('aria-pressed', String(on));
  });
}

function render() {
  renderStatus();
  // No snapshot yet: the brief head and meter would be fabricated numbers, so hide them.
  const head = $('.brief-head');
  if (head) head.hidden = !STATE.data;
  // The sections that only make sense with a snapshot (modes, search, sources) stay
  // reachable but are marked inert so their controls do not pretend to work.
  const controls = $('.controls');
  if (controls) controls.toggleAttribute('data-idle', !STATE.data);
  renderIntro();
  renderTitle();
  syncPressed();
  const events = filteredEvents();
  renderBudgetSummary(events);
  renderReadButton(events);
  renderMeter(events);
  renderFeed(events);
  renderSourcePanel();
  updateTicker();
}

/* ---------------------------------------------------------------- choices */
function choose(patch) {
  STATE.focused = null;
  const sameBudget = patch.minutes !== undefined && patch.minutes === STATE.minutes;
  if (patch.minutes !== undefined) { STATE.mode = 'brief'; STATE.tierFilter = ''; }
  if (patch.mode !== undefined) {
    STATE.mode = patch.mode;
    STATE.tierFilter = ['A', 'B', 'C'].includes(patch.mode) ? patch.mode : '';
  }
  if (patch.category !== undefined) STATE.category = patch.category;
  STATE.animate = true;
  if (patch.minutes !== undefined) {
    if (!BUDGETS.includes(patch.minutes)) return;
    if (sameBudget && STATE.data && !STATE.stale && !STATE.pendingMinutes) {
      STATE.failedMinutes = null;
      render();
      return;
    }
    if (!STATE.data) {
      STATE.minutes = patch.minutes;
      STATE.loadFailed = false;
    }
    STATE.pendingMinutes = patch.minutes;
    STATE.failedMinutes = null;
    render();
    fetchFeed(false, patch.minutes);
    return;
  }
  render();
  announce(t('a11y.mode', { m: t('mode.' + (STATE.mode === 'brief' ? 'brief' : STATE.mode)) }));
}

/* ---------------------------------------------------------------- wiring */
function wire() {
  const start = $('#start-brief');
  if (start) start.onclick = jumpToUnread;
  $$('[data-min]').forEach((button) => {
    button.onclick = () => choose({ minutes: Number(button.dataset.min) });
  });
  $('.mode-list') && $$('.mode-list [data-tier]').forEach((button) => {
    button.onclick = () => choose({ mode: button.dataset.tier });
  });
  $('.tier-options') && $$('.tier-options [data-tier]').forEach((button) => {
    button.onclick = () => {
      const same = button.dataset.tier === STATE.mode;
      choose({ mode: same ? 'all' : button.dataset.tier });
    };
  });
  const search = $('#search');
  if (search) {
    let timer;
    search.addEventListener('input', () => {
      clearTimeout(timer);
      timer = setTimeout(() => { STATE.query = search.value.trim(); STATE.focused = null; render(); }, 120);
    });
  }
  const category = $('#category');
  if (category) category.addEventListener('change', () => {
    STATE.category = category.value;
    STATE.animate = true;
    STATE.focused = null;
    render();
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === '/' && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) {
      event.preventDefault();
      search?.focus();
    }
    if (event.key === 'Escape' && document.activeElement === search) {
      search.value = '';
      STATE.query = '';
      render();
    }
  });
}

/* ---------------------------------------------------------------- snapshot age */
/* static-config.js only carries the Bangkok label; the feed's own updated stamp is
   used for the honest "how old" sentence. */
function noteSnapshotAge() {
  const note = $('#static-note');
  if (!note || !window.PRISM_STATIC) return;
  const stamp = STATE.data?.updated;
  if (!stamp) return;
  const age = relativeAge(stamp);
  const base = t('static.note', { t: window.PRISM_SNAPSHOT, age: '' });
  note.hidden = false;
  note.textContent = age ? t('static.note', { t: window.PRISM_SNAPSHOT, age }) : base;
}

/* ---------------------------------------------------------------- build follow */
let build = window.PRISM_SNAPSHOT || null;
async function followBuild() {
  if (document.hidden || !window.PRISM_STATIC) return;
  try {
    const response = await fetch('static-config.js?t=' + Date.now(), { cache: 'no-store' });
    if (!response.ok) return;
    const match = (await response.text()).match(/PRISM_SNAPSHOT="([^"]+)"/);
    if (!match || match[1] === build) return;
    build = match[1];
    window.PRISM_SNAPSHOT = build;
    await fetchFeed(true);
    noteSnapshotAge();
  } catch { /* keep the readable snapshot */ }
}

/* ---------------------------------------------------------------- language */
document.addEventListener('prism:lang', () => {
  rebuildCategories();
  if (STATE.data) render();
  else renderStatus();
  noteSnapshotAge();
});

/* ---------------------------------------------------------------- boot */
loadRead();
wire();
syncPressed();
renderStatus();
ensureTicker();
fetchFeed(false).then(() => {
  noteSnapshotAge();
  updateTicker();
});

/* The page is a snapshot, but it follows the deploy; a failed update keeps the last good one. */
setInterval(() => { if (!document.hidden) fetchFeed(true); }, 300000);
setInterval(followBuild, 120000);
setInterval(() => {
  if (!STATE.data || document.hidden) return;
  const now = Date.now();
  if (STATE.data.events.some((e) => e.sources.some((s) => s.alert?.state === 'active'
    && (now >= Date.parse(s.alert.expires) || now - Date.parse(s.alert.checked) > 1800000)))) fetchFeed(true);
  noteSnapshotAge();
}, 30000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) { fetchFeed(true); followBuild(); } });

/* Kept for the existing end-to-end check: a failed refresh must not erase the feed. */
window.refresh = () => fetchFeed(true);
