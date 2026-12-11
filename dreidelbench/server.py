"""Loopback-only web UI. All API requests require a per-process token."""

import argparse
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
from urllib.parse import urlparse, parse_qs

from . import PROMPT
from .core import Store

STATIC = Path(__file__).parent / "static"


def make_server(store, port=8787):
    token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass  # Do not log local paths or API request contents.

        def send(self, data, mime="application/json", status=200, filename=None):
            if mime == "application/json":
                data = json.dumps(data, ensure_ascii=False).encode()
            elif isinstance(data, str):
                data = data.encode()
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(data)

        def allowed(self):
            host = self.headers.get("Host", "")
            origin = self.headers.get("Origin")
            valid_hosts = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
            if host not in valid_hosts or (origin and origin != "http://" + host):
                self.send({"error": "Use the local DreidelBench URL"}, status=403)
                return False
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                self.send({"error": "Cross-site requests are blocked"}, status=403)
                return False
            return True

        def authenticated(self):
            if not hmac.compare_digest(self.headers.get("X-Dreidel-Token", "").encode(), token.encode()):
                self.send({"error": "Reload the page to reconnect"}, status=403)
                return False
            return True

        def do_GET(self):
            if not self.allowed():
                return
            parsed = urlparse(self.path)
            route = parsed.path
            try:
                if route.startswith("/api/"):
                    if not self.authenticated():
                        return
                    if route == "/api/state":
                        self.send({"samples": store.samples(), "latest_review": store.latest_review(), "prompt": PROMPT})
                    elif route == "/api/next":
                        self.send(store.next_sample(parse_qs(parsed.query).get("uncertain") == ["1"]))
                    elif route == "/api/annotations":
                        self.send({"samples": store.annotated_samples()})
                    elif route == "/api/sample":
                        self.send(store.sample_review(parse_qs(parsed.query).get("id", [""])[0]))
                    elif route == "/api/results":
                        self.send(store.report())
                    elif route == "/api/references":
                        self.send(store.references())
                    elif route == "/api/export":
                        fmt = parse_qs(parsed.query).get("format", ["json"])[0]
                        if fmt == "csv":
                            self.send(store.csv(), "text/csv; charset=utf-8", filename="dreidelbench-results.csv")
                        else:
                            self.send(json.dumps(store.export(), ensure_ascii=False, indent=2), "application/octet-stream", filename="dreidelbench-audit.json")
                    else:
                        self.send({"error": "Not found"}, status=404)
                elif route == "/reference/guided-dreidel.png":
                    source = store.root / "references" / "guided-dreidel.png"
                    if source.is_file():
                        self.send(source.read_bytes(), "image/png")
                    else:
                        self.send({"error": "Guided reference is not in this local dataset"}, status=404)
                elif route.startswith("/image/"):
                    sample_id = route.removeprefix("/image/")
                    with store.connect() as db:
                        row = db.execute("SELECT mime FROM samples WHERE id=?", (sample_id,)).fetchone()
                    if not row:
                        self.send({"error": "Image not found"}, status=404)
                    else:
                        self.send((store.images / sample_id).read_bytes(), row[0])
                elif route == "/":
                    self.send((STATIC / "index.html").read_text().replace("__TOKEN__", token), "text/html; charset=utf-8")
                elif route in ("/app.js", "/style.css"):
                    mime = "text/javascript; charset=utf-8" if route.endswith(".js") else "text/css; charset=utf-8"
                    self.send((STATIC / route[1:]).read_bytes(), mime)
                else:
                    self.send({"error": "Not found"}, status=404)
            except (OSError, ValueError) as exc:
                self.send({"error": str(exc)}, status=400)

        def do_POST(self):
            if not self.allowed() or not self.authenticated():
                return
            try:
                if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                    raise ValueError("Expected JSON")
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 1024 * 1024:
                    raise ValueError("Request must be smaller than 1 MB")
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict):
                    raise ValueError("Expected an object")
                route = urlparse(self.path).path
                if route == "/api/scan":
                    result = store.scan(body.get("path", "~/Downloads"))
                elif route == "/api/import":
                    result = store.import_files(body["files"], batch=body.get("batch", ""),
                        generation_date=body.get("generation_date"), tier=body.get("tier", "Free"),
                        model=body.get("model", "Default (not recorded)"))
                elif route == "/api/confirm":
                    store.confirm(body["id"], body["provider"])
                    result = {"ok": True}
                elif route == "/api/review":
                    result = store.review(body["id"], body["criteria"], body.get("note", ""), body.get("reviewer", "Researcher"),
                                          expected_review_seq=body["review_seq"])
                elif route == "/api/undo":
                    store.undo(body["seq"])
                    result = {"ok": True}
                else:
                    self.send({"error": "Not found"}, status=404)
                    return
                self.send(result)
            except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
                self.send({"error": str(exc)}, status=400)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description="Local DreidelBench evaluation")
    parser.add_argument("--data", default="data", help="Dataset directory (default: ./data)")
    parser.add_argument("--port", type=int, default=8787)
    args = parser.parse_args()
    store = Store(args.data)
    server = make_server(store, args.port)
    print(f"DreidelBench: http://127.0.0.1:{server.server_port}", flush=True)
    print(f"Dataset: {store.root}\nPress Ctrl+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
