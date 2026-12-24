"""Local CPU research workbench. Python 3.10+, standard library only."""
import json
import secrets
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import cross
import economy
import frontier
import lab
import policy

PAGES = {"policy": "policy", "cross": "cross", "economy": "economic",
         "multi": "desk", "binary": "lab"}
ENGINES = {"连续跨期": ("policy", policy), "跨期": ("cross", cross),
           "经济": ("economic", economy), "多维": ("scenarios", frontier),
           "研究": ("sample", lab)}


def answer(request):
    name, engine = ENGINES[request["q"]]
    if engine is lab:
        if "d" in request:
            return lab.record(request["d"], request["prev"])
    elif "data" in request:
        return engine.snapshot(request["data"], request["events"],
                               request["parent"], request["prev"])
    return json.loads((ROOT / (name + ".json")).read_text("utf-8"))


class LocalHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, kind="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; "
                         "style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path, _, page = self.path.partition("?")
        page = page or "policy"
        if (self.headers.get("Host") != self.server.host or
                path != self.server.route or page not in PAGES):
            return self.send_error(404)
        self.reply((ROOT / (PAGES[page] + ".html")).read_bytes(), "text/html")

    def do_POST(self):
        if (self.path != self.server.route or self.headers.get("Host") != self.server.host
                or self.headers.get("Origin") != "http://" + self.server.host):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 65536:
                return self.send_error(413)
            result = answer(json.loads(self.rfile.read(size)))
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError) as exc:
            result = {"error": str(exc)[:160] or "参数无效"}
        self.reply(json.dumps(result, ensure_ascii=True, sort_keys=True).encode())


def serve():
    with HTTPServer(("127.0.0.1", 0), LocalHandler) as server:
        server.host = "127.0.0.1:" + str(server.server_port)
        server.route = "/" + secrets.token_hex(24)
        url = "http://" + server.host + server.route
        print(url, flush=True)
        if "--silent" not in sys.argv:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    serve()
