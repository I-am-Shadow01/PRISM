"use strict";
(function () {
  const by = id => document.getElementById(id);
  const desk = "compare.html#evidence-ready";
  const methods = [
    ["prism", "PRISM", desk],
    ["lens", "Google Lens / Circle to Search", "https://lens.google/"],
    ["chatgpt", "ChatGPT เปิดค้นเว็บ", "https://chatgpt.com/"],
    ["gemini", "Gemini เปิดค้นเว็บ", "https://gemini.google.com/"],
  ];
  const cases = [
    {id: "meta", headline: "Meta ปิดบัญชีผู้ใช้อายุต่ำกว่า 16 ปีในออสเตรเลีย",
      q: "ในรายงาน Meta ยอด 1,536,000 นับหน่วยอะไร?",
      options: ["บัญชีที่ Meta รายงานว่าจำกัดการเข้าถึง", "จำนวนเด็กแต่ละคน", "จำนวนโพสต์"],
      answer: 0, proof: u => u.hostname === "about.fb.com" && /one-year-update-on-metas-compliance-with-australias-social-media-ban/.test(u.pathname)},
    {id: "sqlite", headline: "ผู้สร้าง SQLite ระบุว่า 3.54.1 เป็นรุ่นสุดท้ายที่เขียนโดยมนุษย์ทั้งหมด",
      q: "หน้า release note รุ่น 3.54.1 ยืนยันข้อไหนได้โดยตรง?",
      options: ["ยืนยันว่าโค้ดทุกบรรทัดมาจากมนุษย์", "ยืนยันวันออกรุ่น แต่ไม่ได้แจกแจงผู้เขียนโค้ดทั้งหมด", "ยืนยันว่ารุ่นนี้ไม่เคยใช้ AI หา bug"],
      answer: 1, proof: u => /^(www\.)?sqlite\.org$/.test(u.hostname) && u.pathname === "/releaselog/3_54_1.html"},
    {id: "bank", headline: "Standard Chartered ปิดบริการออนไลน์ในหลายประเทศ มีรายงานว่าปิดสองวัน",
      q: "ประกาศของธนาคารเองระบุระยะเวลาสองวันไว้หรือไม่?",
      options: ["ระบุสองวัน", "ระบุสี่วัน", "ไม่ระบุระยะเวลาสองวัน"],
      answer: 2, proof: u => u.hostname === "www.sc.com" && u.pathname === "/en/press-release/retail-online-mobile-banking-service-update/"},
    {id: "chud", headline: "UNESCO ขึ้นทะเบียนชุดไทย",
      q: "UNESCO ขึ้นบัญชีชุดไทยในประเภทใด?",
      options: ["มรดกวัฒนธรรมที่จับต้องไม่ได้", "แหล่งมรดกโลกประเภทสถานที่", "มรดกเอกสาร"],
      answer: 0, proof: u => u.hostname === "ich.unesco.org" && /-02321\/?$/.test(u.pathname) ||
        u.hostname === "www.mfa.go.th" && u.pathname === "/en/content/unescochudthai-eng"},
  ];
  const observations = [];
  const participant = typeof crypto.randomUUID === "function" ? crypto.randomUUID() : String(Math.random()).slice(2);
  let order = [], current = null, method = null, began = 0, group = 0;
  const cap = 90000;

  function render() {
    if (observations.length >= cases.length) {
      by("round").hidden = true;
      by("done").hidden = false;
      by("result").textContent = "บันทึกครบ " + observations.length + " รอบ";
      return;
    }
    const index = order[observations.length];
    current = cases[index];
    method = methods[index ^ group];
    by("round").hidden = false;
    by("prompt").textContent = "รอบ " + (observations.length + 1) + " / 4: " + current.q;
    by("headline").textContent = current.headline;
    by("label").textContent = "เริ่มจับเวลาและเปิด " + method[1];
    by("launch").href = method[2];
    by("launch").target = "_blank";
    by("launch").rel = "noopener";
    by("launch").hidden = false;
    by("answer").hidden = by("next").hidden = true;
    by("timer-note").textContent = "";
    by("proof").value = "";
    by("choice").replaceChildren(new Option("เลือกคำตอบ", ""), ...current.options.map((x,i) => new Option(x, i)));
    began = 0;
  }
  by("prepare").onclick = () => {
    group = Number(document.querySelector("input[name=assignment]:checked").value);
    // Rotate order independently of the tool-to-case pairing.
    order = Array.from({length: cases.length}, (_, i) => i ^ [0, 2, 3, 1][group]);
    by("start").hidden = true;
    render();
  };
  by("launch").addEventListener("click", () => {
    if (began) return;
    began = Date.now();
    by("answer").hidden = false;
    by("timer-note").textContent = "เริ่มนับเวลาแล้ว สลับกลับมาส่งคำตอบเมื่อเจอหลักฐาน";
  });
  by("answer").onsubmit = event => {
    event.preventDefault();
    if (!began || observations.length >= cases.length) return;
    const elapsed = Math.max(0, Date.now() - began);
    let proofOK = false;
    try {
      const link = new URL(by("proof").value);
      proofOK = link.protocol === "https:" && !link.username && !link.password && current.proof(link);
    } catch {}
    const right = Number(by("choice").value) === current.answer;
    // Export only derived results, never pasted URLs, queries or device identifiers.
    observations.push({case:current.id, method:method[0], answerCorrect:right, sourceCorrect:proofOK,
      elapsedMs:Math.min(elapsed,cap), complete:right && proofOK && elapsed <= cap});
    began = 0;
    by("answer").hidden = by("launch").hidden = true;
    by("timer-note").textContent = "บันทึกแล้ว";
    by("next").hidden = false;
  };
  by("next").onclick = render;
  by("save").onclick = () => {
    const file = new Blob([JSON.stringify({protocol:"prism-evidence-v1", participant, group, observations},null,2)], {type:"application/json"});
    const address = URL.createObjectURL(file);
    const a = document.createElement("a");
    a.href = address;
    a.download = "prism-evidence-" + participant + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(address), 3000);
  };
}());
