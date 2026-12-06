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

## Vercel: ใช้งานได้แล้ว แต่ต้องสั่งรีเฟรชเอง

**https://prism-khaki-three.vercel.app/** — เสิร์ฟไฟล์ชุดเดียวกับ GitHub Pages
(snapshot `06/12/2026 19:00` ตรงกัน) ผ่าน browser test ทั้ง desktop และ mobile

ต่างจาก Pages ตรงที่ **ไม่มีตัวรีเฟรชอัตโนมัติ** เพราะบัญชีนี้สร้าง token ให้ CI
ไม่ได้ (`vercel tokens create` ตอบ “Cannot create tokens for this app”)

### 4 อย่างที่ทำให้มันพัง และวิธีแก้ที่ใช้ได้จริง

1. **Deployment Protection เปิดอยู่** → คนนอกเห็นหน้า login ไม่ใช่หน้าเว็บ
   ปิดได้จาก CLI จริง ไม่ต้องเข้า dashboard:
   ```
   vercel project protection disable prism --sso
   ```
2. **`vercel deploy` บนเครื่องนี้ต่อ `api.vercel.com` ไม่ได้เลย** — `fetch failed`
   หรือ timeout ทุกครั้ง (เป็นปัญหา Node/networking ของเครื่อง ไม่ใช่ของ Vercel)
   แต่ `vercel ls` กลับทำงานได้ จึงแก้ด้วยการเรียก REST API ตรง
3. **อันตรายจริงคือของที่ CLI ทิ้งไว้ตอนล้ม** — มันสร้าง deployment เปล่า
   (ไม่มี `index.html`) แล้ว Vercel มองว่าเป็น production ตัวใหม่สุด จึงย้าย
   production alias ไปหา → **ลิงก์สาธารณะกลายเป็น 404 เงียบ ๆ** เกิด 3 ครั้ง
   อาการนี้หน้าตาเหมือนปัญหา protection แต่คนละเรื่อง
4. **ทางแก้ที่ใช้จริง:** `deploy/vercel_deploy.py` สร้าง deployment ผ่าน REST
   แล้ว **ตรวจโดเมนจริงหลัง deploy** ถ้ายังไม่เสิร์ฟ build ใหม่ จะชี้ alias ให้เอง
   ```
   POST https://api.vercel.com/v2/deployments/{deploymentId}/aliases?teamId=...
   {"alias":"prism-khaki-three.vercel.app"}
   ```

### ถ้าจะรีเฟรช Vercel ด้วยมือ

```powershell
gh workflow run refresh-pages.yml --ref main     # ให้ Pages ได้ snapshot ใหม่ก่อน
git archive --format=zip -o gh-pages.zip origin/gh-pages
# แตกไฟล์ แล้ว:
python -X utf8 deploy/vercel_deploy.py --dir <โฟลเดอร์ที่แตก>
```

`deploy/vercel_deploy.py` อัปโหลดไฟล์ → สร้าง deployment → รอจน `READY` →
**ตรวจว่าโดเมนจริงเสิร์ฟ build ใหม่หรือยัง** ถ้ายังไม่ชี้ ก็ชี้ alias ให้เอง
ขั้นตอนสุดท้ายนี้คือขั้นที่ `vercel deploy` ทำหายทุกครั้ง

มันอ่าน token จาก `VERCEL_TOKEN` ก่อน ถ้าไม่มีจะใช้ token ที่ `vercel login`
เก็บไว้ — ไม่พิมพ์ token ออกมา และ `--dry-run` ใช้ดูรายการไฟล์ได้โดยไม่ deploy

**สำคัญ:** static export ไม่เน่าแบบที่คิด เพราะ `fresh` ถูกคำนวณและตรึงไว้ตอน
export — หน้า Vercel ที่ค้างหลายวันยังแสดง brief ครบ แต่จะบอกวันที่เก่าตามจริง

### ทำไม Pages ยังเป็นลิงก์หลัก

เพราะมันรีเฟรชเองทุกวันโดยไม่ต้องมีใครสั่ง ส่วน Vercel ต้องมีคนสั่ง
ถ้าวันส่งงานลิงก์ทั้งสองเปิดได้เหมือนกัน แต่ Pages คือลิงก์ที่ไม่ต้องดูแล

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
