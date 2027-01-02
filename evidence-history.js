"use strict";
(function () {
  const history = document.querySelector("#evidence-history");
  if (!history || !window.PRISM_STATIC) return;
  const status = document.querySelector("#history-status");
  const cards = document.querySelector("#history-cards");
  const selected = new URLSearchParams(location.search).get("case");
  const date = new Intl.DateTimeFormat("th-TH", {dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Bangkok"});
  const fmt = value => typeof value === "string" && Number.isFinite(Date.parse(value)) ? date.format(new Date(value)) : "ไม่ทราบเวลา";
  const put = (name, text) => {
    const element = document.createElement(name);
    if (text != null) element.textContent = text;
    return element;
  };
  let loaded = false;
  let loading = false;
  async function load() {
    if (loaded || loading || !history.open) return;
    loading = true;
    status.textContent = "กำลังโหลดประวัติ…";
    try {
      const response = await fetch("api/evidence-ledger.json");
      if (!response.ok) throw Error();
      const data = await response.json();
      if (data.version !== 1 || !data.entries || !Array.isArray(data.active)) throw Error();
      const entries = Object.entries(data.entries);
      const active = new Set(data.active);
      if (selected) entries.sort(([a], [b]) => Number(b === selected) - Number(a === selected));
      const output = document.createDocumentFragment();
      for (const [key, entry] of entries) {
        const panel = window.PrismEventEvidence?.render(entry.proof, "th");
        if (!panel || !/^(?:event-|claim-)[a-z0-9-]{8,48}$/.test(key)) continue;
        const card = put("details");
        card.className = "desk-card snapshot-event";
        card.open = key === selected;
        const revisions = Array.isArray(entry.previous) ? entry.previous : [];
        card.append(put("summary", entry.proof.title + (active.has(key) ? "" : " · ผลจากรอบก่อน")));
        card.append(put("p", "พบครั้งแรก " + fmt(entry.firstSeen) + " · ตรวจพบล่าสุด " +
          fmt(entry.lastSeen) + " (เวลาไทย)"));
        const share = put("a", "เปิดลิงก์ตรงของผลตรวจนี้");
        share.href = "compare.html?case=" + encodeURIComponent(key) + "#evidence-history";
        card.append(share, panel);
        if (revisions.length) {
          const older = put("details");
          older.append(put("summary", "เปรียบเทียบกับผลก่อนหน้า (" + revisions.length + " รุ่น)"));
          for (const revision of revisions) {
            const previousPanel = window.PrismEventEvidence.render(revision.proof, "th");
            if (previousPanel) older.append(put("p", "ผลของรอบ " + fmt(revision.lastSeen)), previousPanel);
          }
          card.append(older);
        } else card.append(put("p", "ยังไม่พบว่าหลักฐานที่แสดงเปลี่ยนจากรอบก่อน"));
        output.append(card);
      }
      status.textContent = entries.length ? "เก็บผลย้อนหลังสูงสุด " + data.retentionDays +
        " วัน ผลเก่าไม่ใช่ผลตรวจรอบล่าสุด" : "ยังไม่มีผลย้อนหลัง";
      if (selected && !Object.hasOwn(data.entries, selected)) status.textContent += " · ไม่พบผลที่เปิดจากลิงก์นี้แล้ว";
      cards.replaceChildren(output);
      loaded = true;
    } catch {
      status.textContent = "เปิดประวัติไม่ได้ตอนนี้ ปิดแล้วเปิดใหม่เพื่อลองอีกครั้ง";
    } finally { loading = false; }
  }
  history.hidden = false;
  history.addEventListener("toggle", load);
  if (selected || location.hash === "#evidence-history") {
    history.open = true;
    load();
  }
}());
