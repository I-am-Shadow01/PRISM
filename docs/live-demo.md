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

## สองโฮสต์ ต่างกันตรงไหน

| | GitHub Pages | Vercel |
|---|---|---|
| URL | `i-am-shadow01.github.io/PRISM/` | `prism-khaki-three.vercel.app` |
| รีเฟรช | อัตโนมัติทุกวัน | **manual** (`vercel --prod` ใน `site/`) |
| ใช้เมื่อ | ลิงก์ที่ส่งให้กรรมการ | ลิงก์สำรอง/โดเมนสั้น |

Vercel ทำ auto-refresh ไม่ได้เพราะบัญชีนี้ไม่มีสิทธิ์สร้าง token สำหรับ CI
(`vercel tokens create` ตอบ “Cannot create tokens for this app”)
ถ้าได้สิทธิ์หรือ connect repo ใน dashboard เมื่อไร ขั้นตอน Vercel ใน workflow
จะทำงานทันทีโดยไม่ต้องแก้โค้ด เพราะมี `if: env.VERCEL_TOKEN != ''` กันไว้แล้ว

**สำคัญ:** static export ไม่เน่าแบบที่คิด เพราะ `fresh` ถูกคำนวณและตรึงไว้ตอน
export — หน้า Vercel ที่ค้างหลายวันยังแสดง brief ครบ แต่จะบอกวันที่เก่าตามจริง

### ข้อควรระวังของ Vercel (เจอมาจริงวันนี้)

- **เฉพาะ production alias เท่านั้นที่เปิดสาธารณะ** — `prism-xxxx-...vercel.app`
  (URL ของ deployment) จะเจอหน้า login ของ Vercel ไม่ใช่หน้าเว็บเรา
  ห้ามส่ง URL แบบนั้นให้ใคร
- ถ้า deploy ล้มกลางทาง **alias อาจหลุดและได้ 404** ซึ่งเกิดขึ้นจริงตอนที่
  `api.vercel.com` ตอบ `fetch failed` ผูกคืนได้ด้วย:
  ```
  vercel alias set <deployment-url> prism-khaki-three.vercel.app
  ```
- ด้วยเหตุนี้ **GitHub Pages จึงเป็นลิงก์หลัก** และ Vercel เป็นลิงก์สำรอง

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
