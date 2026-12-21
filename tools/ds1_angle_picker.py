"""Serve the local DS1 offset sheet. Only the choices file is writable."""
import json
import shutil
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = Path(__file__).resolve().parents[1] / "gallery/ds1-angle-picker.html"
ART = PAGE.resolve().parents[1] / "art/area_art/ds1"
FILE = ART / "ds1-angles.json"
HOST = "127.0.0.1"
PORT = 18732
LOCK = threading.Lock()


def read():
    data = json.loads(FILE.read_text(encoding="utf-8"))
    if len(data) != 37 or any(a not in (-20, 20, None) for a in data.values()):
        raise ValueError("Invalid offset data")
    return data


class Picker(BaseHTTPRequestHandler):
    def send_file(self, path, mime):
        with path.open("rb") as source:
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            shutil.copyfileobj(source, self.wfile)

    def do_GET(self):
        if self.headers.get("Host") != f"{HOST}:{PORT}":
            return self.send_error(403)
        if self.path == "/":
            return self.send_file(PAGE, "text/html; charset=utf-8")
        if self.path == "/choices":
            with LOCK:
                return self.send_file(FILE, "application/json")
        if self.path in self.server.images:
            return self.send_file(self.server.images[self.path], "image/png")
        self.send_error(404)

    def do_POST(self):
        host = f"{HOST}:{PORT}"
        if (self.path != "/choices" or self.headers.get("Host") != host
                or self.headers.get("Origin") != "http://" + host
                or self.headers.get_content_type() != "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 200:
                raise ValueError
            change = json.loads(self.rfile.read(size))
            key, angle = change["id"], change["angle"]
            with LOCK:
                data = read()
                if key not in data or angle not in (-20, 20, None):
                    raise ValueError
                data[key] = angle
                temp = FILE.with_suffix(".json.tmp")
                temp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
                temp.replace(FILE)
                self.send_file(FILE, "application/json")
        except (ValueError, KeyError, TypeError):
            self.send_error(400)
        except OSError:
            self.send_error(500)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    with ThreadingHTTPServer((HOST, PORT), Picker) as server:
        server.images = {}
        for scene in read():
            suffix = "-spaced" if scene == "2a" else ""
            name = f"region-{scene}-straight{suffix}.png"
            server.images["/" + name] = ART / name
        server.serve_forever()
