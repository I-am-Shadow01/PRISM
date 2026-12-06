# Public demo — what the link is, and what it is not

**Canonical (auto-refresh): https://i-am-shadow01.github.io/PRISM/**
**Mirror (auto-refresh): https://prism-khaki-three.vercel.app/**

## สิ่งที่มันเป็น

- หน้าเว็บจริงที่เสิร์ฟ **ผลลัพธ์ของ engine ตัวจริง** — `serve.current_data()` แล้ว
  `prism.brief()` ถูกเรียกตอน export ไม่ใช่ตอนเปิดหน้า เบราว์เซอร์ไม่ได้จัดอันดับเอง
- **snapshot ที่มีวันที่กำกับ** หน้าเว็บเขียนเองว่า “ไม่ใช่ฟีดสด”
- สร้างจาก **8 แหล่งที่มีสิทธิ์เผยแพร่ชัดเจน** เท่านั้น (Wikimedia CC BY-SA 4.0,
  TMD Open Data Common G0, USGS public domain, EMSC CC BY 4.0)
- **ลิงก์ GitHub Pages รีเฟรชเองทุก 30 นาที** ด้วย
  `.github/workflows/refresh-pages.yml` ซึ่งรัน ingest จริง → build จริง → export
  → push `gh-pages` → deploy Vercel; ทุก push เข้า `main` ก็รันทันทีเช่นกัน
- ถ้าขั้นตอนใดล้มเหลว **snapshot เดิมยังอยู่** ไม่มีวันที่ลิงก์กลายเป็นหน้าว่าง

## Vercel: รีเฟรชเองทุกวันแล้ว

**https://prism-khaki-three.vercel.app/** — เสิร์ฟไฟล์ชุดเดียวกับ GitHub Pages
ผ่าน browser test ทั้ง desktop และ mobile

ตั้งแต่ 6 ธ.ค. 2026 CI build ใหม่ **ทุก 30 นาที และทุก push เข้า `main`** แล้ว deploy
ขึ้นทั้ง Pages และ Vercel ใน run เดียวกัน (repo secret `VERCEL_TOKEN`, token ชื่อ
`prism-ci-github-actions`, scope เฉพาะโปรเจกต์ `prism`, หมดอายุ 2027-12-06)
หน้าเว็บที่เปิดค้างอยู่จะ poll `static-config.js` ทุก 2 นาที พอ build marker เปลี่ยน
ก็ดึง feed ใหม่มาแสดงเองโดยไม่ต้อง reload

**สิ่งที่เคยติด:** การสร้าง token ต้องยืนยันตัวตนด้วยรหัส 6 หลักจาก authenticator
(2FA) ซึ่งคนเท่านั้นทำได้ ไม่ใช่ข้อจำกัดของแพ็กเกจ — พอสร้างเสร็จ ที่เหลือ CI
ทำงานเองทั้งหมด ไม่ต้องมีคนสั่งอีก

**ถ้า token หมดอายุหรือถูก revoke:** สร้างใหม่ที่
<https://vercel.com/account/tokens> (scope = โปรเจกต์ `prism`) แล้ว
`gh secret set VERCEL_TOKEN -R I-am-Shadow01/PRISM` — ขั้น Vercel ใน CI
จะถูกข้ามอัตโนมัติถ้า secret ว่าง (`if: env.VERCEL_TOKEN != ''`) ลิงก์เดิมจะยัง
เปิดได้ด้วย snapshot เก่า ไม่กลายเป็น 404

### ทำไมมันพังซ้ำ ๆ (สาเหตุจริง)

1. **Deployment Protection เปิดอยู่** → คนนอกเห็นหน้า login ไม่ใช่หน้าเว็บ
   ปิดได้จาก CLI จริง ไม่ต้องเข้า dashboard:
   ```
   vercel project protection disable prism --sso
   ```
2. **สาเหตุที่แท้จริงของการกลับมา 404 ซ้ำ ๆ: โปรเจกต์ผูก Git ไว้ที่ branch `main`**
   ทุกครั้งที่ `git push` Vercel จะ deploy **root ของ repo** ซึ่งไม่มี `index.html`
   → ได้ deployment เปล่าที่ `READY` → Vercel ถือเป็น production ตัวใหม่สุด →
   **ย้าย production alias ไปหา → ลิงก์สาธารณะกลายเป็น 404 เงียบ ๆ**
   เกิดขึ้นทุกครั้งที่ push ไม่ใช่ครั้งเดียว
   แก้ด้วยการตัด link ทิ้ง:
   ```
   DELETE https://api.vercel.com/v9/projects/prism/link?teamId=...
   ```
   (`PATCH` เปลี่ยน `productionBranch` ไม่ได้ — API ตอบ `should NOT have
   additional property link`)

   **สถานะปัจจุบัน: link ถูกตัดออกแล้ว และ CI ไม่พึ่ง link นั้น** — ถ้าใครไป
   เชื่อม Git ใน dashboard ใหม่ ต้องตั้ง Production Branch เป็น `gh-pages`
   ก่อน ไม่งั้นอาการ 404 จะกลับมาทันที
3. **`vercel deploy` บนเครื่องนี้ต่อ `api.vercel.com` ไม่ได้เลย** — `fetch failed`
   หรือ timeout ทุกครั้ง (ปัญหา Node/networking ของเครื่อง) และเมื่อมันล้มกลางทาง
   ก็ทิ้ง deployment เปล่าไว้ ทำให้เกิดอาการเดียวกับข้อ 2
4. **ทางแก้ที่ใช้จริง:** `deploy/vercel_deploy.py` สร้าง deployment ผ่าน REST
   แล้ว **ตรวจโดเมนจริงหลัง deploy** ถ้ายังไม่เสิร์ฟ build ใหม่ จะชี้ alias ให้เอง
   ```
   POST https://api.vercel.com/v2/deployments/{deploymentId}/aliases?teamId=...
   {"alias":"prism-khaki-three.vercel.app"}
   ```

### ถ้าจะรีเฟรช Vercel ด้วยมือ (ไม่จำเป็นแล้ว — ใช้เมื่อ CI ล่ม)

```powershell
gh workflow run refresh-pages.yml --ref main     # รัน ingest → export → Vercel → gh-pages
```

`deploy/vercel_deploy.py` อัปโหลดไฟล์ → สร้าง deployment → รอจน `READY` →
**ตรวจว่าโดเมนจริงเสิร์ฟ build ใหม่หรือยัง** ถ้ายังไม่ชี้ ก็ชี้ alias ให้เอง
ขั้นตอนสุดท้ายนี้คือขั้นที่ `vercel deploy` ทำหายทุกครั้ง

มันอ่าน token จาก `VERCEL_TOKEN` ก่อน ถ้าไม่มีจะใช้ token ที่ `vercel login`
เก็บไว้ — ไม่พิมพ์ token ออกมา และ `--dry-run` ใช้ดูรายการไฟล์ได้โดยไม่ deploy

**สำคัญ:** static export ไม่เน่าแบบที่คิด เพราะ `fresh` ถูกคำนวณและตรึงไว้ตอน
export — หน้า Vercel ที่ค้างหลายวันยังแสดง brief ครบ แต่จะบอกวันที่เก่าตามจริง

### ทำไม Pages ยังเป็นลิงก์หลัก

เพราะมันเป็นที่เก็บต้นฉบับของ snapshot ที่ CI push ขึ้น (Vercel deploy จากไฟล์
ชุดเดียวกันใน run เดียวกัน) และไม่ต้องพึ่ง token ของบัญชีใคร
ถ้าวันส่งงานลิงก์ทั้งสองเปิดได้เหมือนกันและมีวันที่ตรงกัน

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
