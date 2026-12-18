#!/usr/bin/env python3
"""Run the web page on your own computer, the same way Vercel serves it.

    python dev_server.py            then open http://localhost:8000

Set ANTHROPIC_API_KEY first if you want the "Write a fresh summary" button to work.
"""
import json, os, sys
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "api"))
import radar as R

class Dev(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=HERE, **k)

    def do_POST(self):
        if self.path.rstrip("/") != "/api/radar":
            self.send_error(404); return
        body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
        today = date.fromisoformat(body["today"]) if body.get("today") else None
        out = json.dumps(R.radar(body.get("tools_csv", ""), body.get("inbox_csv", ""), today, bool(body.get("ai")))).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"Subscriptions radar on http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Dev).serve_forever()
