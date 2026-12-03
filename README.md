# Portfolio — Mouad

Static site. No build step, no dependencies. The folder is self-contained: `index.html`,
`projects/`, `assets/` and `serve.py` must stay together (pages link to `../assets/...`).
Fonts and the favicon are self-hosted — the site makes **zero external requests**.

## View it

**Quickest:** double-click `index.html`.

**Best (videos seek properly, security headers on):**

```
python serve.py            # http://localhost:8765/  (localhost only)
python serve.py 8000       # custom port
python serve.py --host 0.0.0.0 80   # expose to the network (see warning below)
```

`serve.py` supports HTTP Range requests, so MP4 demos stream and scrub instead of
showing a black box. Any static server with Range support (nginx, `npx serve`, Netlify,
GitHub Pages, Vercel) works too.

## What serve.py enforces

- **Security headers on every response:** Content-Security-Policy (everything from
  `'self'`; inline styles/scripts allowed because the pages embed them),
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`.
- **No directory listing**; `serve.py`, `README.md`, dotfiles and `*.bak` are never served.
- **Pinned MIME types** (immune to Windows registry quirks that can serve SVG as text).
- **HTTP Range** with a 32 MB per-request cap and proper 416 handling.
- **Caching:** HTML revalidates on every load (`no-cache`); media is cached 7 days.

Binding to `0.0.0.0` exposes the machine to the network — put a reverse proxy with
TLS (nginx/Caddy/caddyfile on a VPS, or Cloudflare) in front if this faces the internet.

## Deploy

Upload the whole folder to any static host. Keep the structure:

```
portfolio/
  index.html
  resume.html
  projects/       5 project detail pages
  assets/         images, videos, fonts, favicon, resume PDF
  serve.py        (optional; only needed for self-hosting)
```

If your host allows custom headers, mirror the ones above; the site itself is fully
static and self-contained.

If you change your résumé, edit `resume.html` and re-print to PDF at A4
(Edge/Chrome → Print → Save as PDF, margins: none, background graphics on),
saving over `assets/Mouad-El-Hourre-Resume.pdf`.

## Structure

- `index.html` — home: about, 10 project cards, skills, experience, contact
- `projects/whiteboard-drawing-robot.html` — P-05
- `projects/pen-plotter-tictactoe.html` — P-06
- `projects/yolo-lab-parts.html` — P-07
- `projects/exam-solver.html` — P-08
- `projects/voice-assistant.html` — P-09
  (P-10 gripper card links to the YOLO page)
- `assets/fonts/` — self-hosted Space Grotesk + JetBrains Mono (SIL OFL), `fonts.css`
- `assets/favicon.svg` — site icon (used by all 7 pages)
- `assets/style.css` — shared styles for the project pages
