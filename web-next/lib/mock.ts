import type { Feed, PrismEvent, Source, Tier } from './types';

/**
 * Synthetic feed for designing the UI. Nothing here is real news: every title is prefixed "[ตัวอย่าง]" and the
 * publishers are placeholders. The shape matches what export_static.py writes to api/feed-N.json.
 */
const NOW = Date.now(); // fixed per page load, so read-state fingerprints stay stable across refreshes
const ago = (min: number) => new Date(NOW - min * 60000).toISOString();
const ahead = (min: number) => new Date(NOW + min * 60000).toISOString();

const TITLES: [string, string][] = [
  ['ระดับน้ำในพื้นที่ลุ่มน้ำตัวอย่างเพิ่มขึ้นต่อเนื่อง ผู้อยู่อาศัยริมน้ำควรเตรียมพร้อม', 'สภาพอากาศ'],
  ['ประกาศปรับเวลาเดินรถสายตัวอย่างในช่วงวันหยุดยาว', 'การเดินทาง'],
  ['หน่วยงานตัวอย่างเปิดรับสมัครทุนการศึกษาระดับปริญญาตรีรอบใหม่', 'การศึกษา'],
  ['ค่าฝุ่นละอองในพื้นที่ตัวอย่างเกินเกณฑ์ช่วงเช้า แนะนำลดกิจกรรมกลางแจ้ง', 'สิ่งแวดล้อม'],
  ['โรงพยาบาลตัวอย่างขยายเวลาให้บริการคลินิกวัคซีนเสริม', 'สาธารณสุข'],
  ['อัตราแลกเปลี่ยนตัวอย่างเคลื่อนไหวแคบก่อนการประชุมนโยบายการเงิน', 'เศรษฐกิจ'],
  ['มาตรการลดหย่อนภาษีตัวอย่างสำหรับผู้ประกอบการรายย่อยมีผลสิ้นเดือน', 'เศรษฐกิจ'],
  ['ทางหลวงสายตัวอย่างปิดซ่อมบำรุงบางช่วง ใช้เส้นทางเลี่ยงได้', 'การเดินทาง'],
  ['มหาวิทยาลัยตัวอย่างประกาศปรับตารางสอบปลายภาค', 'การศึกษา'],
  ['ศูนย์เฝ้าระวังตัวอย่างรายงานผู้ป่วยไข้หวัดใหญ่เพิ่มขึ้นเล็กน้อย', 'สาธารณสุข'],
  ['โครงการปลูกป่าชายเลนตัวอย่างเปิดให้อาสาสมัครลงทะเบียน', 'สิ่งแวดล้อม'],
  ['พยากรณ์อากาศตัวอย่าง: ฝนฟ้าคะนองกระจายบางพื้นที่ช่วงบ่าย', 'สภาพอากาศ'],
  ['ราคาผลผลิตทางการเกษตรตัวอย่างทรงตัวในตลาดกลาง', 'เศรษฐกิจ'],
  ['ระบบจองตั๋วรถไฟตัวอย่างปรับปรุงหน้าชำระเงิน', 'การเดินทาง'],
  ['ห้องสมุดตัวอย่างจัดกิจกรรมอ่านออกเสียงสำหรับเด็ก', 'การศึกษา'],
  ['งานแสดงสินค้าตัวอย่างเปิดให้เข้าชมสุดสัปดาห์นี้', 'เศรษฐกิจ'],
  ['คอนเสิร์ตการกุศลตัวอย่างประกาศรายชื่อศิลปิน', 'สังคม'],
  ['ร้านอาหารตัวอย่างเปิดสาขาใหม่ใกล้สถานีรถไฟฟ้า', 'สังคม'],
  ['ผลการแข่งขันกีฬาตัวอย่างรอบคัดเลือกประจำสัปดาห์', 'สังคม'],
  ['รีวิวสมาร์ตโฟนรุ่นตัวอย่างเปิดตัวในไทย', 'สังคม'],
];
const PUBLISHERS = ['สำนักข่าวตัวอย่าง ก', 'สำนักข่าวตัวอย่าง ข', 'หน่วยงานตัวอย่าง ค', 'สำนักข่าวตัวอย่าง ง'];
const LICENCE = { license: 'CC BY 4.0 (ตัวอย่าง)', licenseUrl: 'https://creativecommons.org/licenses/by/4.0/' };

function sourcesFor(i: number): Source[] {
  const count = 1 + (i % 3 === 0 ? 2 : i % 2);
  return Array.from({ length: count }, (_, k) => {
    const s: Source = {
      id: `mock-s${i}-${k}`, publisher: PUBLISHERS[(i + k) % PUBLISHERS.length], title: '[ตัวอย่าง] ' + TITLES[i][0],
      url: 'https://example.com/mock/' + i + '-' + k, published: ago(90 + i * 47 + k * 13), datePrecision: 'minute',
      summary: 'สรุปตัวอย่างความยาวสั้น ใช้ดูการจัดวางของบรรทัดรายละเอียดในหน้าจอเท่านั้น',
      ...(k === 0 ? LICENCE : {}),
    };
    if (i === 0 && k === 0) s.alert = { state: 'active', messageType: 'Alert', identifier: 'mock-alert-1', expires: ahead(360), checked: ago(10), areas: ['พื้นที่ตัวอย่าง 1', 'พื้นที่ตัวอย่าง 2'] };
    if (i === 1 && k === 0) s.revisions = [{ observed: ago(300), title: '[ตัวอย่าง] พาดหัวฉบับแรกก่อนปรับถ้อยคำ' }];
    if (i === 2 && k === 0) s.citations = [{ url: 'https://example.com/mock/ref', publisher: 'หน่วยงานตัวอย่าง', title: 'เอกสารอ้างอิงตัวอย่าง' }];
    return s;
  });
}

function buildEvents(): PrismEvent[] {
  return TITLES.map(([title, category], i) => {
    const tier: Tier = i < 8 ? 'A' : i < 15 ? 'B' : 'C';
    return {
      id: 'mock-e' + i, tier, title: '[ตัวอย่าง] ' + title, published: ago(90 + i * 47), datePrecision: 'minute',
      fresh: i !== 6 && i !== 13, categories: i % 5 === 0 ? [category, 'ประเด็นตัวอย่าง'] : [category],
      sources: sourcesFor(i), costSeconds: 40 + (i * 7) % 36,
      reason: 'เหตุผลตัวอย่าง: จัดอยู่ระดับ ' + tier + ' เพื่อดูการจัดวางข้อความอธิบายการจัดอันดับ',
      uncertainty: 'ความไม่แน่นอนตัวอย่าง: ข้อมูลนี้เป็นข้อมูลจำลอง ไม่ใช่ข่าวจริง',
      related: i % 4 === 0 ? [{ id: 'mock-e' + (i + 1), title: '[ตัวอย่าง] ' + TITLES[i + 1][0] }] : [],
    };
  });
}

const CARDS: Record<number, number> = { 3: 4, 5: 6, 10: 12, 15: 16 }; // same counts the real budgets give

export function buildMockFeed(minutes: number): Feed {
  const events = buildEvents();
  return {
    updated: ago(25),
    total: events.length,
    events,
    brief: events.slice(0, CARDS[minutes] ?? 6),
    sourceStatus: PUBLISHERS.map((publisher, i) => ({
      publisher, ok: i !== 3, empty: false, count: 4 + i, freshness: i === 2 ? 'stale' : 'recent', freshWindowHours: 72,
      releaseCleared: i !== 3, license: 'CC BY 4.0 (ตัวอย่าง)', checkAgeMinutes: 12 + i * 20, successRate: i === 3 ? 0.4 : 1, lastPublished: ago(120 + i * 60),
    })),
  };
}
