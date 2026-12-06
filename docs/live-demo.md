# Public demo — what the link is, and what it is not

**Canonical (auto-refresh): https://i-am-shadow01.github.io/PRISM/**
**Mirror (manual refresh): https://prism-khaki-three.vercel.app/**

## สิ่งที่มันเป็น

- หน้าเว็บจริงที่เสิร์ฟ **ผลลัพธ์ของ engine ตัวจริง** — `serve.current_data()` แล้ว
  `prism.brief()` ถูกเรียกตอน export ไม่ใช่ตอนเปิดหน้า เบราว์เซอร์ไม่ได้จัดอันดับเอง
- **snapshot ที่มีวันที่กำกับ** หน้าเว็บเขียนเองว่า “ไม่ใช่ฟีดสด”
- สร้างจาก **8 แหล่งที่มีสิทธิ์เผยแพร่ชัดเจน** เท่านั้น (Wikimedia CC BY-SA 4.0,
  TMD Open Data Common G0, USGS public domain, EMSC CC BY 4.0)
- **ลิงก์ GitHub Pages รีเฟรชเองทุกวัน 04:00 ICT** ด้วย
  `.github/workflows/refresh-pages.yml` ซึ่งรัน ingest จริง → build จริง → export
  → push `gh-pages`
- ถ้าขั้นตอนใดล้มเหลว **snapshot เดิมยังอยู่** ไม่มีวันที่ลิงก์กลายเป็นหน้าว่าง

## Vercel: deploy ได้ แต่ยังใช้เป็นลิงก์ไม่ได้

deploy สำเร็จและไฟล์ถูกต้อง (ตรวจ `/api/feed-5.json` ได้ 200) แต่โปรเจกต์เปิด
**Deployment Protection** อยู่ คนนอกที่ไม่มีบัญชี Vercel จึงเห็นหน้า login
ไม่ใช่หน้าเว็บ — ทั้ง URL ของ deployment และ production alias

สิ่งที่ทำแล้วและไม่พอ:

- `vercel promote` สำเร็จ แต่ไม่ได้ปิด protection
- `vercel alias set` ผูก alias คืนได้ชั่วคราว แต่ระบบจัดสรรคืนให้ deployment
  ที่ยังถูกป้องกัน
- `vercel tokens create` ใช้ไม่ได้: “Cannot create tokens for this app”
  บัญชีนี้ไม่มีสิทธิ์สร้าง token ให้ CI

**วิธีแก้ที่เหลืออยู่ (ต้องทำใน dashboard 20 วินาที):**
Project → Settings → Deployment Protection → ปิด Vercel Authentication
สำหรับ Production แล้วลิงก์จะกลับมาใช้ได้ทันที

ถ้าปิดแล้วและอยากให้รีเฟรชเอง: connect repo ใน dashboard หรือให้สิทธิ์สร้าง token
ขั้นตอน Vercel ใน workflow พร้อมอยู่แล้ว (`if: env.VERCEL_TOKEN != ''`)

**สรุป: ลิงก์ที่ส่งกรรมการคือ GitHub Pages เท่านั้น**

**สำคัญ:** static export ไม่เน่าแบบที่คิด เพราะ `fresh` ถูกคำนวณและตรึงไว้ตอน
export — หน้า Vercel ที่ค้างหลายวันยังแสดง brief ครบ แต่จะบอกวันที่เก่าตามจริง

### บทเรียนจากการลองวันนี้

- **Deployment Protection ชนะทุกอย่าง** — แม้ผูก alias ถูกต้องแล้ว ก็ยังได้ 404
  ถ้า deployment ถูกป้องกัน ไม่ต้องเสียเวลาผูกซ้ำ ต้องปิดที่ dashboard เท่านั้น
- **`api.vercel.com` ล่มได้กลาง deploy** — เจอ `fetch failed` สองครั้ง
  deployment ถูกสร้างแต่ขั้นตอน alias ไม่จบ ทำให้ลิงก์ที่เคยใช้ได้กลายเป็น 404
  โดยไม่มีอะไรเตือน
- ด้วยเหตุนี้ **GitHub Pages จึงเป็นลิงก์หลักเพียงลิงก์เดียว** ที่ส่งให้กรรมการ

## สิ่งที่มันไม่ใช่

- ไม่ใช่ฟีดสดวินาทีต่อวินาที (ตัวเลือกสดคือรัน `serve.py --demo --refresh-minutes 15`
  บนเครื่อง — ใช้ตอนอัดวิดีโอ)
- ไม่ใช่เดโมข่าวทั่วไป: ยังไม่มีสิทธิ์เผยแพร่ media RSS
- ไม่ใช่ fact-checking: จัดกลุ่มและจัดชั้นจากพาดหัวเท่านั้น

## ตรวจซ้ำเองได้

```powershell
python -X utf8 static_test.py --url https://i-am-shadow01.github.io/PRISM --out docs/evidence
```

ตรวจ: ทุก asset ตอบ 200, การ์ดตรงกับ JSON ที่ export, 8 แถวแหล่งข่าว,
ไม่มี page error, ไม่มี request ที่ล้ม, ไม่มี horizontal scroll บนมือถือ

## สร้างใหม่ด้วยมือ

```powershell
python prism.py ingest --demo
python prism.py build --demo
python -X utf8 export_static.py --out site
python -X utf8 static_test.py            # เสิร์ฟ site/ ที่พอร์ต 8770
```

หรือสั่ง CI: `gh workflow run refresh-pages.yml --ref main`

## ทำไมไม่ใช้ tunnel

tunnel (ngrok/cloudflared) ผูกกับเครื่องนี้ ถ้าคอมหลับหรือรีสตาร์ท ลิงก์ที่กรรมการ
เปิดค้างไว้จะตาย และ URL เปลี่ยนทุกครั้งที่รีสตาร์ท GitHub Pages ไม่มีค่าใช้จ่าย
และไม่ขึ้นกับว่าคอมเราออนไลน์หรือไม่ — แลกกับการที่ข้อมูลเป็น snapshot รายวัน

## ข้อจำกัดที่ต้องพูดตามจริง

- snapshot เก่าสุดที่ยังใช้ได้คือของเมื่อวาน; ถ้า CI ล้มติดกันหลายวัน ข้อมูลจะเก่า
  และ `export_static.py` จะไม่ยอมเผยแพร่ brief ที่ว่าง
- เดโมมี 17 กลุ่ม และ **ไม่มีข่าวหมวด C เลย** (A 11 / B 6) เพราะแหล่งที่มีสิทธิ์
  ไม่มีบันเทิง → ตัวกรอง noise จึงยังไม่ถูกพิสูจน์บนเดโมนี้
