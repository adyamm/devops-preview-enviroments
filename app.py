import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status, body = response(self.path)
        payload = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def response(path):
    if path == "/health":
        return 200, {"status": "ok"}
    if path == "/":
        return 200, {
            "branch": os.getenv("PREVIEW_BRANCH", "local"),
            "commit": os.getenv("PREVIEW_COMMIT", "local"),
            "version": Path(__file__).with_name("version.txt").read_text().strip(),
        }
    return 404, {"error": "not found"}


if __name__ == "__main__":
    with ThreadingHTTPServer(("0.0.0.0", 8080), Handler) as server:
        server.serve_forever()
