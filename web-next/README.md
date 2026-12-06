# PRISM web, Next.js edition

A Next.js 16 (App Router, TypeScript) port of the PRISM UI. It lives beside `web/`, which stays the
canonical site: `serve.py`, `export_static.py` and the daily Pages workflow still use `web/`.

```
npm install
npm run dev          # http://localhost:3000, proxies /api/* to `python serve.py` on :8769
npm run build        # static export to out/
npm run typecheck
```

Dev needs the Python server running with event data (`python prism.py ingest`, `build`, then
`python serve.py`), otherwise the page shows "โหลดข้อมูลไม่สำเร็จ". Set `PRISM_API_ORIGIN` to
point the proxy somewhere else.

## Static export and base path

Production builds are `output: 'export'`. The host decides the base path, so build once per host:

```
NEXT_PUBLIC_BASE_PATH=/PRISM npm run build     # GitHub Pages (canonical link)
npm run build                                  # Vercel mirror, served at /
```

Wrap `out/` with the data exactly like `web/`:

```
python export_static.py --web web-next/out --out site
```

`public/` must never contain an `api/` folder or fixture data; `export_static.py` writes those.

## What is copied, not ported

`public/study.html`, `study.js`, `research-study.*` and `style.css` are verbatim copies of the files in
`web/` (plain static pages; the app links to them with a normal `<a>`). `app/globals.css` is
`web/style.css` with the font URLs made relative. Keep both in step with `web/` until `web/` is retired.

## Not wired up

- `serve.py` sends `Content-Security-Policy: default-src 'self'`, which blocks Next's inline bootstrap
  scripts. The live recording path therefore stays on `web/`.
- The GitHub Actions workflow still builds from `web/`. Switching the public demo is a workflow change
  and needs explicit authorization.

## One source for style, wording and the pre-paint script

`web/` owns `style.css`, `dropdown.css`, `dict.js` (every Thai and English string), `prefs.js` and the study pages.
`scripts/sync-from-web.mjs` copies them into this app and runs before `dev` and `build`, so a change is made once, in `web/`.
Do not edit `app/globals.css`, `app/ui/dropdown.css`, `lib/dict.json` or the copies in `public/` by hand.

Language and colour mode: `lib/i18n.tsx` holds the language, `app/ui/PrefsBar.tsx` holds both controls. The study pages stay Thai.
