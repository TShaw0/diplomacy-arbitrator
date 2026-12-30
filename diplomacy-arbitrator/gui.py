"""Local server for the map editor. Run: python gui.py"""
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from mapfile import check, parse

HERE = Path(__file__).parent
FILES = {"/": ("editor.html", "text/html"), "/editor.js": ("editor.js", "text/javascript")}


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path not in FILES:
            return self.send_error(404)
        name, kind = FILES[self.path]
        self.reply((HERE / name).read_bytes(), kind)

    def do_POST(self):
        """Run the same Python checker on the text sent by the page."""
        text = self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8-sig")
        m = check(parse(text))
        result = {"errors": m.errors, "warnings": m.warnings,
                  "spaces": [vars(s) for s in m.spaces.values()],
                  "links": [[a, b, mark, bridge] for (a, b), (mark, bridge) in m.links.items()]}
        self.reply(json.dumps(result).encode(), "application/json")


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8000), Handler)
    print("Map editor at http://127.0.0.1:8000  (Ctrl+C to stop)")
    webbrowser.open("http://127.0.0.1:8000")
    server.serve_forever()
