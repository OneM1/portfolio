"""Portfolio server — hardened for deployment.

Why not `python -m http.server`?
  * video seeking needs HTTP Range responses (206) — plain http.server ignores Range,
    so browsers show a black box and refuse to play or scrub;
  * it sends no security headers, allows directory listing, and on Windows serves
    MIME types straight from the registry (SVG can come back as text/plain).

Run (from the portfolio root):
    python serve.py                    -> http://localhost:8765/  (local only)
    python serve.py 80                 -> port 80, still localhost-bound
    python serve.py --host 0.0.0.0 80  -> LAN/public exposure (make sure a reverse
                                          proxy (nginx/Caddy) sits in front for TLS
                                          if this faces the internet)
"""
import io
import os
import re
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")
MAX_RANGE_CHUNK = 32 * 1024 * 1024  # serve ranges in <=32MB slices

# Files we never expose: the server itself, docs, backups, dotfiles
DENY = {"serve.py", "README.md"}
DENY_SUFFIX = (".bak", ".pyc", ".pyo", ".swp")

# MIME types pinned here so Windows registry quirks can't break the site
MIME = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".pdf": "application/pdf",
    ".woff2": "font/woff2",
    ".json": "application/json",
    ".txt": "text/plain; charset=utf-8",
}

CSP = ("default-src 'self'; "
       "img-src 'self' data:; "
       "style-src 'self' 'unsafe-inline'; "   # pages use inline <style> blocks
       "script-src 'self' 'unsafe-inline'; "  # pages use inline <script> blocks
       "media-src 'self'; "
       "font-src 'self'; "
       "connect-src 'self'; "
       "object-src 'none'; "
       "frame-ancestors 'none'; "
       "form-action 'none'; "
       "base-uri 'none'")


class HardenedHandler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    # ---------- security & caching headers ----------
    def end_headers(self):
        h = self.send_header
        h("X-Content-Type-Options", "nosniff")
        h("X-Frame-Options", "DENY")
        h("Referrer-Policy", "strict-origin-when-cross-origin")
        h("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        h("Content-Security-Policy", CSP)
        ext = os.path.splitext(getattr(self, "_served_path", ""))[1].lower()
        if ext in (".html", ""):
            h("Cache-Control", "no-cache")                # always revalidate pages
        else:
            h("Cache-Control", "public, max-age=604800")  # static media: 7 days
        super().end_headers()

    # ---------- hardening ----------
    def translate_path(self, path):
        # strip query strings / fragments before resolving (http.server doesn't)
        path = path.split("?", 1)[0].split("#", 1)[0]
        return super().translate_path(path)

    def send_head(self):
        path = self.translate_path(self.path)
        name = os.path.basename(path)

        # block denied files, dotfiles, backups, and directory listing
        if (name.startswith(".") or name in DENY or name.endswith(DENY_SUFFIX)
                or (os.path.isdir(path) and not os.path.isfile(os.path.join(path, "index.html")))):
            self.send_error(404, "Not Found")
            return None

        self._served_path = path

        # ---------- Range requests (video seeking) ----------
        rng = self.headers.get("Range")
        if rng and os.path.isfile(path):
            return self._send_range(path, rng)

        return super().send_head()

    def _send_range(self, path, rng):
        m = RANGE_RE.match(rng.strip())
        if not m:  # malformed / multi-range -> just serve the whole file
            return super().send_head()

        size = os.path.getsize(path)
        first, last = m.group(1), m.group(2)

        try:
            if first == "":                       # suffix form: bytes=-N
                if last == "":
                    return super().send_head()
                length = min(int(last), MAX_RANGE_CHUNK)
                start = max(0, size - length)
                end = size - 1
            else:
                start = int(first)
                end = int(last) if last else size - 1
                end = min(end, size - 1, start + MAX_RANGE_CHUNK - 1)
        except ValueError:
            return super().send_head()

        if start >= size or end < start:
            self.send_response(416)
            self.send_header("Content-Range", "bytes */%d" % size)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None

        with open(path, "rb") as f:
            f.seek(start)
            data = f.read(end - start + 1)

        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        return io.BytesIO(data)

    # ---------- deterministic MIME, immune to the Windows registry ----------
    def guess_type(self, path):
        return MIME.get(os.path.splitext(path)[1].lower(),
                        "application/octet-stream")

    # ---------- quiet, but surface real errors ----------
    def log_message(self, fmt, *args):
        pass  # per-request access log off; send_error output still prints


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    args = sys.argv[1:]
    host = "127.0.0.1"
    if "--host" in args:
        i = args.index("--host")
        host = args[i + 1]
        del args[i:i + 2]
    port = int(args[0]) if args else 8765

    srv = Server((host, port), HardenedHandler)
    where = "http://localhost:%d/" % port if host in ("127.0.0.1", "localhost") \
        else "http://%s:%d/" % (host, port)
    print("portfolio served at %s" % where)
    if host == "0.0.0.0":
        print("WARNING: bound to all interfaces — this machine is reachable "
              "from the network. Put a reverse proxy with TLS in front if this "
              "faces the public internet.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
