"""Vercel entrypoint: a small web app (standard library only) that serves the page,
the data files and the radar itself at POST /api/radar."""
import json, os, sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "api"))
import radar as R

# Only these files are served, so the code itself is never exposed.
FILES = {"/": "index.html", "/index.html": "index.html", "/data/tools.csv": "data/tools.csv",
         "/data/inbox.csv": "data/inbox.csv", "/data/latest.json": "data/latest.json"}
TYPES = {".html": "text/html; charset=utf-8", ".csv": "text/csv; charset=utf-8", ".json": "application/json"}


def app(environ, start_response):
    path, method = environ.get("PATH_INFO") or "/", environ.get("REQUEST_METHOD", "GET")

    if path.rstrip("/") == "/api/radar" and method == "POST":
        try:
            size = int(environ.get("CONTENT_LENGTH") or 0)
            body = json.loads(environ["wsgi.input"].read(size) or b"{}")
            today = date.fromisoformat(body["today"]) if body.get("today") else None
            out = R.radar(body.get("tools_csv", ""), body.get("inbox_csv", ""), today, bool(body.get("ai")))
            status = "200 OK"
        except Exception as e:
            out, status = {"error": str(e)}, "400 Bad Request"
        data = json.dumps(out).encode()
        start_response(status, [("Content-Type", "application/json"), ("Cache-Control", "no-store"),
                                ("Content-Length", str(len(data)))])
        return [data]

    name = FILES.get(path)
    if name and method in ("GET", "HEAD") and os.path.exists(os.path.join(HERE, name)):
        with open(os.path.join(HERE, name), "rb") as f:
            data = f.read()
        start_response("200 OK", [("Content-Type", TYPES[os.path.splitext(name)[1]]), ("Content-Length", str(len(data)))])
        return [data] if method == "GET" else [b""]

    start_response("404 Not Found", [("Content-Type", "text/plain")])
    return [b"Not found"]
