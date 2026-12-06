import { fingerprint, fmt, safeHref } from '@/lib/format';
import type { PrismEvent, Source } from '@/lib/types';
import Disclosure from './ui/Disclosure';

const tierNames = { A: 'มีประโยชน์', B: 'ข่าวทั่วไป', C: 'ลดความสำคัญ' } as const;
const alertStates: Record<string, string> = {
  active: 'อยู่ในช่วงประกาศ', expired: 'หมดอายุ', unknown: 'ยังยืนยันสถานะปัจจุบันไม่ได้',
  scheduled: 'ยังไม่เริ่มมีผล', inactive: 'ไม่ใช่ประกาศที่มีผล',
};

function ExtLink({ url, children }: { url?: string; children: React.ReactNode }) {
  const href = safeHref(url);
  return href ? <a href={href} target="_blank" rel="noopener noreferrer">{children}</a> : <a>{children}</a>;
}

function SourceItem({ s }: { s: Source }) {
  return (
    <li>
      <ExtLink url={s.url}>{s.publisher + ' — ' + s.title}</ExtLink>
      <div className="quiet">{fmt(s.published, s.datePrecision)}</div>
      {s.summary && s.summary !== s.title && <p className="summary-text">{s.summary}</p>}
      {s.citations && s.citations.length > 0 && (
        <div className="citations">
          <strong>แหล่งอ้างอิงต้นทาง</strong>
          {s.citations.map((c, i) => <ExtLink key={i} url={c.url}>{(c.publisher ? c.publisher + ' — ' : '') + c.title}</ExtLink>)}
        </div>
      )}
      {s.license && (
        <p className="licence">
          {'สรุปและตัดทอนจาก ' + s.publisher + ' ภายใต้ '}
          <ExtLink url={s.licenseUrl}>{s.license}</ExtLink>
          {', ต้นฉบับคือลิงก์ด้านบน'}
        </p>
      )}
      {s.alert && (
        <>
          <p>{'สถานะประกาศ: ' + (alertStates[s.alert.state ?? ''] || 'ไม่ทราบ') + ', หมดอายุ ' + fmt(s.alert.expires)}</p>
          {s.alert.areas && s.alert.areas.length > 0 && <p>{'พื้นที่ตามประกาศ: ' + s.alert.areas.join(', ')}</p>}
        </>
      )}
      {s.revisions && s.revisions.length > 0 && (
        <Disclosure summary="ประวัติการเปลี่ยนพาดหัว">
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
  const fp = fingerprint(e);
  const isRead = seenFp === fp;
  const active = e.sources.find((s) => s.alert && s.alert.state === 'active');
  const licences = Array.from(new Set(e.sources.map((s) => s.license).filter(Boolean)));
  const publishers = Array.from(new Set(e.sources.map((s) => s.publisher)));

  return (
    <article className="event" id={'event-' + e.id}>
      {active?.alert && (
        <div className="alert">
          <strong>ประกาศเตือนภัยจากกรมอุตุนิยมวิทยา</strong>
          <span>{'มีผลตามเวลาที่ต้นทางระบุถึง ' + fmt(active.alert.expires) + ', ตรวจประกาศล่าสุดก่อนตัดสินใจ'}</span>
          {active.alert.areas && active.alert.areas.length > 0 && <span>{'พื้นที่ตามประกาศ: ' + active.alert.areas.join(', ')}</span>}
          <span className="quiet">{'ตรวจต้นทางล่าสุด ' + fmt(active.alert.checked)}</span>
        </div>
      )}
      <div className="meta">
        <span className={'tier tier-' + e.tier}>{tierNames[e.tier]}</span>
        <span>{fmt(e.published, e.datePrecision)}</span>
        <span>{e.sources.length + ' รายการต้นทาง'}</span>
        {!e.fresh && <span className="stale">ข้อมูลเก่าหรือเวลาไม่ชัดเจน</span>}
        {!isRead && <span className="new">{seenFp ? 'มีข้อมูลใหม่' : 'ยังไม่อ่าน'}</span>}
      </div>
      <h3>{e.title}</h3>
      <div className="tags">{(e.categories || []).map((c) => <span key={c}>{c}</span>)}</div>
      <p className="attribution">
        {'รายงานจาก ' + publishers.join(', ')}
        {licences.length > 0 && <span className="quiet">{', เนื้อหาต้นฉบับ ' + licences.join(', ')}</span>}
      </p>
      <Disclosure className="evidence" summary="หลักฐานต้นทางและเหตุผลการจัดอันดับ">
        <p>{e.reason}</p>
        <p className="quiet">{e.uncertainty}</p>
        <ol>{e.sources.map((s) => <SourceItem key={s.id} s={s} />)}</ol>
        <p className="quiet">จำนวนรายการต้นทางไม่ได้หมายถึงจำนวนหลักฐานที่เป็นอิสระ</p>
      </Disclosure>
      {e.related && e.related.length > 0 && (
        <Disclosure className="related" summary={'ประเด็นที่อาจเกี่ยวข้อง (' + e.related.length + ')'}>
          {e.related.map((r) => (
            <button key={r.id} type="button" className="related-link" onClick={() => onFocusRelated(r.id)}>{r.title}</button>
          ))}
          <p className="quiet">ระบบพบความคล้ายคลึงของพาดหัว ยังไม่ยืนยันว่าเป็นเหตุการณ์เดียวกัน</p>
        </Disclosure>
      )}
      <div className="actions">
        <span className="quiet">{'ประมาณ ' + (e.costSeconds || 60) + ' วินาที'}</span>
        <button type="button" onClick={() => onRead(e)}>{isRead ? 'อ่านแล้ว' : 'ทำเครื่องหมายว่าอ่านแล้ว'}</button>
      </div>
    </article>
  );
}
