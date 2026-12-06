import { fingerprint, safeHref } from '@/lib/format';
import { useI18n } from '@/lib/i18n';
import type { PrismEvent, Source } from '@/lib/types';
import Disclosure from './ui/Disclosure';

const ALERT_STATES = ['active', 'expired', 'unknown', 'scheduled', 'inactive'];

function ExtLink({ url, children }: { url?: string; children: React.ReactNode }) {
  const href = safeHref(url);
  return href ? <a href={href} target="_blank" rel="noopener noreferrer">{children}</a> : <a>{children}</a>;
}

function SourceItem({ s }: { s: Source }) {
  const { t, fmt } = useI18n();
  return (
    <li>
      <ExtLink url={s.url}>{s.publisher + ' — ' + s.title}</ExtLink>
      <div className="quiet">{fmt(s.published, s.datePrecision)}</div>
      {s.summary && s.summary !== s.title && <p className="summary-text">{s.summary}</p>}
      {s.citations && s.citations.length > 0 && (
        <div className="citations">
          <strong>{t('cite.title')}</strong>
          {s.citations.map((c, i) => <ExtLink key={i} url={c.url}>{(c.publisher ? c.publisher + ' — ' : '') + c.title}</ExtLink>)}
        </div>
      )}
      {s.license && (
        <p className="licence">
          {t('licence.a', { p: s.publisher })}
          <ExtLink url={s.licenseUrl}>{s.license}</ExtLink>
          {t('licence.b')}
        </p>
      )}
      {s.alert && (
        <>
          <p>{t('alert.status', { s: t(ALERT_STATES.includes(s.alert.state ?? '') ? 'alert.' + s.alert.state : 'alert.other'), t: fmt(s.alert.expires) })}</p>
          {s.alert.areas && s.alert.areas.length > 0 && <p>{t('alert.areas', { a: s.alert.areas.join(', ') })}</p>}
        </>
      )}
      {s.revisions && s.revisions.length > 0 && (
        <Disclosure summary={t('card.history')}>
          {s.revisions.map((r, i) => <p key={i}>{fmt(r.observed) + ' — ' + r.title}</p>)}
        </Disclosure>
      )}
    </li>
  );
}

export default function EventCard(
  { e, seenFp, onRead, onFocusRelated }:
  { e: PrismEvent; seenFp: string | undefined; onRead: (e: PrismEvent) => void; onFocusRelated: (id: string) => void },
) {
  const { t, fmt } = useI18n();
  const fp = fingerprint(e);
  const isRead = seenFp === fp;
  const active = e.sources.find((s) => s.alert && s.alert.state === 'active');
  const licences = Array.from(new Set(e.sources.map((s) => s.license).filter(Boolean)));
  const publishers = Array.from(new Set(e.sources.map((s) => s.publisher)));

  return (
    <article className="event" id={'event-' + e.id}>
      {active?.alert && (
        <div className="alert">
          <strong>{t('alert.title')}</strong>
          <span>{t('alert.valid', { t: fmt(active.alert.expires) })}</span>
          {active.alert.areas && active.alert.areas.length > 0 && <span>{t('alert.areas', { a: active.alert.areas.join(', ') })}</span>}
          <span className="quiet">{t('alert.checked', { t: fmt(active.alert.checked) })}</span>
        </div>
      )}
      <div className="meta">
        <span className={'tier tier-' + e.tier}>{t('tier.' + e.tier)}</span>
        <span>{fmt(e.published, e.datePrecision)}</span>
        <span>{t('card.sources', { n: e.sources.length })}</span>
        {!e.fresh && <span className="stale">{t('card.stale')}</span>}
        {!isRead && <span className="new">{seenFp ? t('card.updated') : t('card.unread')}</span>}
      </div>
      <h3>{e.title}</h3>
      <div className="tags">{(e.categories || []).map((c) => <span key={c}>{c}</span>)}</div>
      <p className="attribution">
        {t('card.reportedBy', { p: publishers.join(', ') })}
        {licences.length > 0 && <span className="quiet">{t('card.licence', { l: licences.join(', ') })}</span>}
      </p>
      <Disclosure className="evidence" summary={t('card.evidence')}>
        <p>{e.reason}</p>
        <p className="quiet">{e.uncertainty}</p>
        <ol>{e.sources.map((s) => <SourceItem key={s.id} s={s} />)}</ol>
        <p className="quiet">{t('card.evidenceNote')}</p>
      </Disclosure>
      {e.related && e.related.length > 0 && (
        <Disclosure className="related" summary={t('card.related', { n: e.related.length })}>
          {e.related.map((r) => (
            <button key={r.id} type="button" className="related-link" onClick={() => onFocusRelated(r.id)}>{r.title}</button>
          ))}
          <p className="quiet">{t('card.relatedNote')}</p>
        </Disclosure>
      )}
      <div className="actions">
        <span className="quiet">{t('card.cost', { n: e.costSeconds || 60 })}</span>
        <button type="button" onClick={() => onRead(e)}>{isRead ? t('card.read') : t('card.markRead')}</button>
      </div>
    </article>
  );
}
