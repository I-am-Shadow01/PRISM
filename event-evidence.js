"use strict";
(function () {
  const explanation = "https://www.usgs.gov/faqs/why-do-usgs-earthquake-magnitudes-differ-those-published-other-agencies";
  const languages = {
    th: {
      quake: "เทียบข้อมูลจากต้นทาง", warning: "ลำดับเวลาของประกาศ",
      same: "รายงานระบุขนาดเท่ากัน", different: "รายงานระบุขนาดต่างกัน",
      depths: "รายงานระบุความลึกต่างกัน", type: "มาตรา", unknown: "ไม่ระบุมาตรา", size: "ขนาด", depth: "ความลึก",
      coordinates: "พิกัดศูนย์กลาง", time: "เวลาเกิด (เวลาไทย)", km: "กม.",
      exact: "เปิดบันทึกเหตุการณ์", feed: "เปิดชุดข้อมูลต้นทาง", upstream: "ต้นทางที่รายงานระบุ",
      matching: "จับคู่จากเวลาและพิกัด ไม่ได้แปลว่าแหล่งข้อมูลตรวจวัดแยกกัน",
      unclear: "มีหลายเหตุใกล้กันจนจับคู่ไม่ได้อย่างมั่นใจ จึงไม่รวมรายงาน",
      single: "พบรายงานการตรวจวัดเดียวในข้อมูลชุดนี้ จึงยังเทียบข้ามแหล่งไม่ได้",
      incomparable: "บางรายงานใช้คนละมาตราหรือไม่ระบุมาตรา จึงไม่ฟันธงจากตัวเลขเหล่านั้น",
      shared: "บางรายงานอ้างต้นทางเดียวกัน", limit: "ข้อมูลนี้บอกตำแหน่งและขนาดที่รายงาน ไม่ได้บอกสาเหตุหรือยืนยันความเสียหาย",
      why: "ทำไมตัวเลขจึงต่างกัน? อ่านคำอธิบายจาก USGS",
      warningURL: "เปิดประกาศกรมอุตุฯ", issued: "ออกประกาศ", starts: "เริ่มมีผลตามประกาศ", ends: "สิ้นสุดตามประกาศ",
      warningLimit: "ยืนยันได้ว่าออกประกาศ ไม่ใช่หลักฐานว่าเกิดผลกระทบตามที่เตือน",
      noDates: "ชุดข้อมูลนี้ไม่ระบุวันเวลาของประกาศที่ใช้ทำไทม์ไลน์ได้", timezone: "เวลาไทย",
    },
    en: {
      quake: "Compare source records", warning: "Warning timeline",
      same: "Reports give the same magnitude", different: "Reports give different magnitudes",
      depths: "Reports give different depths", type: "scale", unknown: "scale not supplied", size: "Magnitude", depth: "Depth",
      coordinates: "Epicentre coordinates", time: "Origin time (Thailand)", km: "km",
      exact: "Open event record", feed: "Open original dataset", upstream: "Named upstream contributor",
      matching: "Matched using event time and coordinates. The reports may share measurement data.",
      unclear: "Several events are too close to match confidently; reports were not combined.",
      single: "Only one observation is available in this snapshot; there is nothing to compare yet.",
      incomparable: "Some scales differ or are missing. Those magnitudes are not compared directly.",
      shared: "Some reports name the same contributor", limit: "These records give reported location and magnitude, not the cause or observed damage.",
      why: "Why do estimates differ? Read the USGS explanation",
      warningURL: "Open the TMD warning", issued: "Issued", starts: "Effective from", ends: "Effective until",
      warningLimit: "This establishes that a warning was issued, not that its predicted impacts occurred.",
      noDates: "No usable timeline dates are supplied for this warning.", timezone: "Thailand time",
    },
  };
  function el(tag, text, cls) {
    const out = document.createElement(tag);
    if (text != null) out.textContent = text;
    if (cls) out.className = cls;
    return out;
  }
  function link(url, label) {
    try {
      const u = new URL(url);
      if (u.protocol !== "https:" || u.username || u.password) return null;
      const a = el("a", label);
      a.href = u.href; a.target = "_blank"; a.rel = "noopener noreferrer";
      return a;
    } catch { return null; }
  }
  function originalCheck(check, lang) {
    const th = lang !== "en";
    const panel = el("section", null, "event-dossier original-check");
    panel.append(el("h4", th ? "ตรวจพาดหัวกับหลักฐานต้นทาง" : "Check the headline against primary evidence"));
    if (check.status !== "source-compared") {
      const reason = {
        ambiguous: th ? "พบรายงานต้นทางมากกว่าหนึ่งฉบับที่อาจตรงกัน จึงยังไม่จับคู่" : "Several original reports could match.",
        "source-unavailable": th ? "รอบนี้เปิดฟีดต้นทางไม่ได้" : "The primary feed could not be read on this run.",
      }[check.status] || (th ? "ยังไม่พบรายงานต้นทางที่ตรงกับข่าวนี้" : "No matching report was found.");
      panel.append(el("p", reason, "quiet"));
      return panel;
    }
    if (check.kind === "youtube-music-payout") {
      panel.querySelector("h4").textContent = th ? "YouTube ตัดรายได้ส่วนไหน?" : "Which YouTube revenue is affected?";
      panel.append(el("p", th ? "YouTube ประกาศว่ากำลังทยอยตัดเพลงที่สร้างด้วย AI ทั้งหมดออกจากส่วนแบ่งรายได้ค่าสมาชิก"
        : "YouTube says it is rolling out the exclusion of fully AI-generated tracks from subscription payouts."));
      panel.append(el("p", th ? "ไม่ใช่ประกาศตัดรายได้ทุกประเภท และยังไม่ได้บอกว่าเพลงที่ใช้ AI ช่วยบางส่วนเข้าเกณฑ์นี้"
        : "This is not a ban on all revenue and does not establish that partly AI-assisted tracks are excluded.", "quiet"));
      const source = link(check.url, th ? "อ่านประกาศของ YouTube" : "Read YouTube’s announcement");
      if (source && new URL(source.href).hostname === "blog.youtube") panel.append(source);
      return panel;
    }
    if (check.kind === "bank-bulletin" || check.kind === "unesco-inscription") {
      const bank = check.kind === "bank-bulletin";
      panel.querySelector("h4").textContent = th ? "เอกสารต้นทางยืนยันได้แค่ไหน" : "What the primary document supports";
      const what = bank
        ? (th ? "ธนาคารแจ้งว่าพบกิจกรรมผิดปกติ ระงับบริการออนไลน์และมือถือชั่วคราวในหลายตลาด และกำลังทยอยกู้บริการ"
          : "The bank says it detected unusual activity, temporarily suspended online and mobile banking in multiple markets, and is restoring services.")
        : (th ? "ทะเบียน UNESCO และกระทรวงการต่างประเทศไทยระบุตรงกันว่า ชุดไทยขึ้นบัญชีมรดกวัฒนธรรมที่จับต้องไม่ได้ ในการประชุมครั้งที่ " + check.sessionNumber
          : "UNESCO and Thailand’s Foreign Ministry record Chud Thai’s inscription in the intangible cultural heritage list at session " + check.sessionNumber);
      const limit = bank
        ? (th ? "ประกาศนี้ไม่ได้ระบุว่าสาเหตุคือการโจมตี ไม่ยืนยันระยะเวลาสองวัน และไม่ยืนยันว่าข้อมูลลูกค้ารั่ว"
          : "The statement does not establish an attack, a two-day duration, or a customer data breach.")
        : (th ? "เป็นการขึ้นบัญชีมรดกวัฒนธรรมที่จับต้องไม่ได้ ไม่ใช่การขึ้นทะเบียนสถานที่เป็นมรดกโลก"
          : "This is an intangible cultural heritage inscription, not a World Heritage site listing.");
      panel.append(el("p", what), el("p", (th ? "วันที่ในเอกสาร " : "Document date ") + check.publishedOn),
        el("p", limit, "quiet"));
      const original = link(check.url, bank ? (th ? "เปิดประกาศธนาคาร" : "Open the bank statement") : "UNESCO");
      if (original) panel.append(original);
      const context = link(check.contextUrl, th ? "กระทรวงการต่างประเทศไทย" : "Thai Ministry of Foreign Affairs");
      if (context) { const refs = el("p"); refs.append(context); panel.append(refs); }
      return panel;
    }
    if (check.kind === "sqlite-release-date") {
      panel.querySelector("h4").textContent = th ? "ตรวจรุ่นและวันออกจากต้นทาง" : "Checked the version and date";
      panel.append(el("p", (th ? "บันทึกการออกรุ่นของ SQLite ระบุว่าเวอร์ชัน " : "SQLite’s release note lists version ") +
        check.version + (th ? " ออกวันที่ " : " as released on ") + check.releasedOn));
      const source = link(check.url, th ? "เปิดบันทึกการออกรุ่นของ SQLite" : "Open the SQLite release note");
      if (source && new URL(source.href).hostname === "www.sqlite.org") panel.append(source);
      const statement = link(check.statementUrl, th ? "อ่านคำชี้แจงเรื่องการใช้ AI ของ SQLite" : "Read SQLite’s statement about AI use");
      if (statement && /^https:\/\/www\.sqlite\.org\/news\.html#\d{4}_\d{2}_\d{2}$/.test(statement.href)) {
        panel.querySelector("h4").textContent = th ? "เทียบพาดหัวกับเอกสาร SQLite สองฉบับ" : "Compare the headline with two SQLite records";
        panel.append(el("p", th ? "SQLite ระบุว่าโค้ดจนถึงรุ่น " + check.version + " เขียนโดยมนุษย์ทั้งหมด และหลังจากนั้นเริ่มให้ AI ช่วยเสนอแพตช์"
          : "SQLite says code through " + check.version + " was human-written and it began using agents to suggest patches afterward."));
        panel.append(el("p", th ? "นี่เป็นคำชี้แจงจากผู้พัฒนาเอง ไม่ใช่ผลตรวจสอบโค้ดจากแหล่งอิสระ"
          : "This is a statement from the project, not an independent audit of the code.", "quiet"), statement);
      } else {
        panel.append(el("p", th ? "บันทึกนี้ยืนยันวันออกเวอร์ชันเท่านั้น ไม่ได้บอกว่าใครหรืออะไรเขียนโค้ด"
          : "This record supports the release date only. It does not establish who or what wrote the code.", "quiet"));
      }
      return panel;
    }
    const fmt = new Intl.NumberFormat(th ? "th-TH" : "en");
    const counts = check.counts;
    const title = th ? "จากพาดหัว" : "From the headline";
    const company = th ? "จากรายงานของ Meta" : "From Meta’s own report";
    const unit = th ? " บัญชี" : " accounts";
    const facts = el("ul", null, "dossier-points");
    for (const [label, key] of [["Instagram", "instagram"], ["Facebook", "facebook"]]) {
      const h = check.headlineCounts[label], c = counts[key];
      const difference = c - h;
      const delta = difference ? (th ? " · ต่างกัน " : " · difference: ") + fmt.format(Math.abs(difference)) + unit : "";
      facts.append(el("li", label + ": " + title + " " + fmt.format(h) + " · " + company + " " + fmt.format(c) + unit + delta));
    }
    panel.append(facts, el("p", (th ? "ยอดสะสมที่ Meta รายงาน " : "Meta’s cumulative total: ") +
      fmt.format(counts.total) + unit + (th ? " ถึง " : " through ") + check.asOf),
      el("p", th ? "ตัวเลขคือบัญชีที่ Meta รายงานว่าได้จำกัดการเข้าถึง ไม่ใช่จำนวนคน และไม่ใช่ตัวเลขยืนยันจากแหล่งอิสระ"
        : "These figures count accounts Meta says it restricted, not people. They are not independently verified.", "quiet"));
    const source = link(check.url, th ? "เปิดรายงานตัวเลขของ Meta" : "Open Meta’s primary report");
    if (source && new URL(source.href).hostname === "about.fb.com") panel.append(source);
    const context = el("p");
    const regulator = link("https://www.esafety.gov.au/about-us/industry-regulation/social-media-age-restrictions/faqs",
      th ? "อ่านขอบเขตกฎจากหน่วยงานออสเตรเลีย" : "Read the scope of the rule from the Australian regulator");
    if (regulator) context.append(regulator);
    panel.append(context);
    return panel;
  }
  function render(event, lang = "th") {
    const checks = event.sources?.map(s => s.originalCheck).filter(check =>
      ["meta-au-account-counts", "sqlite-release-date", "bank-bulletin", "unesco-inscription", "youtube-music-payout"].includes(check?.kind)) || [];
    const original = checks.find(check => check.status === "source-compared") || checks[0];
    if (original) return originalCheck(original, lang);
    const evidence = event.evidence;
    if (!evidence || !Array.isArray(evidence.records) || !evidence.records.length) return null;
    const tr = languages[lang] || languages.th;
    const date = new Intl.DateTimeFormat(lang === "en" ? "en-GB" : "th-TH", {
      year: "numeric", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit",
      hourCycle: "h23", timeZone: "Asia/Bangkok", calendar: "gregory"
    });
    const stamp = (value) => typeof value === "string" && Number.isFinite(Date.parse(value)) ? date.format(new Date(value)) : "";
    const num = (value) => Number.isFinite(value) ? String(value) : "";
    const box = el("section", null, "event-dossier");
    if (evidence.scope === "warning-issued") {
      const record = evidence.records[0];
      // A pre-upgrade snapshot lacks these fields entirely.
      if (!Object.hasOwn(record, "announcedAt")) return null;
      box.append(el("h4", tr.warning), el("p", tr.warningLimit, "quiet"));
      const time = el("ol", null, "dossier-timeline");
      for (const [label, field] of [[tr.issued, "announcedAt"], [tr.starts, "effectiveAt"], [tr.ends, "expiresAt"]]) {
        const text = stamp(record[field]);
        if (!text) continue;
        const item = el("li");
        const when = el("time", text + " (" + tr.timezone + ")");
        when.dateTime = record[field];
        item.append(el("strong", label + " "), when);
        time.append(item);
      }
      if (time.childElementCount) box.append(time);
      else box.append(el("p", tr.noDates, "quiet"));
      const a = link(record.url, record.recordUrlExact ? tr.warningURL : tr.feed);
      if (a) box.append(a);
      return box;
    }
    const compare = evidence.comparison;
    if (evidence.scope !== "earthquake-observation" || !compare) return null;
    box.append(el("h4", tr.quake));
    const points = el("ul", null, "dossier-points");
    for (const s of compare.magnitudeByScale || []) {
      const same = s.minimum === s.maximum;
      const values = num(s.minimum) + (same ? "" : "–" + num(s.maximum));
      points.append(el("li", (same ? tr.same : tr.different) + " " + values + " (" + tr.type + " " + s.scale.toUpperCase() + ")"));
    }
    if (compare.depthRangeKm && compare.depthRangeKm[0] !== compare.depthRangeKm[1]) {
      points.append(el("li", tr.depths + " " + compare.depthRangeKm.map(num).join("–") + " " + tr.km));
    }
    if (compare.scalesNotComparable) points.append(el("li", tr.incomparable));
    if (compare.sharedUpstream?.length) points.append(el("li", tr.shared + ": " + compare.sharedUpstream.join(", ").toUpperCase()));
    if (points.childElementCount) box.append(points);
    box.append(el("p", evidence.ambiguousMatch ? tr.unclear : evidence.records.length > 1 ? tr.matching : tr.single, "quiet"));
    const records = el("ul", null, "dossier-records");
    for (const r of evidence.records) {
      const li = el("li");
      li.append(el("strong", r.publisher || r.sourceId));
      const facts = el("dl");
      const add = (name, value) => { if (value) facts.append(el("dt", name), el("dd", value)); };
      add(tr.size, num(r.magnitude) + " (" + (r.magnitudeType ? r.magnitudeType.toUpperCase() : tr.unknown) + ")");
      add(tr.time, stamp(r.observedAt));
      add(tr.depth, Number.isFinite(r.depthKm) ? num(r.depthKm) + " " + tr.km : "");
      add(tr.coordinates, Number.isFinite(r.latitude) && Number.isFinite(r.longitude)
        ? num(r.latitude) + ", " + num(r.longitude) : "");
      add(tr.upstream, r.originAgency?.toUpperCase());
      li.append(facts);
      const a = link(r.url, r.recordUrlExact ? tr.exact : tr.feed);
      if (a) li.append(a);
      records.append(li);
    }
    box.append(records, el("p", tr.limit, "quiet"), link(explanation, tr.why));
    return box;
  }
  window.PrismEventEvidence = { render };
}());
