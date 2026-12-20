#!/usr/bin/env python3
"""Run the web page on your own computer, using the same app.py that Vercel runs.

    python dev_server.py            then open http://localhost:8000

Set ANTHROPIC_API_KEY first if you want the "Write a fresh summary" button to work.
"""
import os
from wsgiref.simple_server import make_server, WSGIRequestHandler
from app import app

class Quiet(WSGIRequestHandler):
    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"Subscriptions radar on http://localhost:{port}")
    make_server("127.0.0.1", port, app, handler_class=Quiet).serve_forever()
