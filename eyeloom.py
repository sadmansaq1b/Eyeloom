"""Eyeloom: a map of visual techniques, woven from your own image library.

  python eyeloom.py                 open the app
  python eyeloom.py --library DIR   use this library folder from now on
  python eyeloom.py --serve [PORT]  no window: serve the app for a browser (development)
  python eyeloom.py --smoke         open the window, check that it loads, close (tests)

The window shows a small web page served from this PC only (127.0.0.1). Nothing is sent anywhere.
"""
import io
import json
import os
import re
import secrets
import shutil
import sys
import threading
import time
import unicodedata
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from PIL import Image, ImageOps

VERSION = "1.0.0"
APP = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
UI, SAMPLES = APP / "ui", APP / "samples"
CONFIG = Path(os.environ.get("EYELOOM_CONFIG") or Path.home() / ".eyeloom" / "config.json")
DEFAULT_LIBRARY = Path.home() / "Documents" / "Eyeloom"
SETS = {"own", "client", "study", "sample"}
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")
MAX_BYTES = 80 * 1024 * 1024
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".ttf": "font/ttf", ".svg": "image/svg+xml", ".webp": "image/webp", ".json": "application/json; charset=utf-8"}


class Oops(Exception):
    """A problem to show to the person using the app."""


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    if isinstance(data, list):  # one entry per line, so the file is easy to read and compare
        text = "[\n" + ",\n".join(json.dumps(e, ensure_ascii=False) for e in data) + "\n]\n"
    else:
        text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    tmp.write_text(text, "utf-8")
    tmp.replace(path)


def read_config():
    try:
        return json.loads(CONFIG.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


class Library:
    """A folder with library.json and images/<id>.webp plus a small images/<id>.s.webp."""

    def __init__(self, root):
        self.root = Path(root)
        self.file, self.images = self.root / "library.json", self.root / "images"
        self.lock = threading.Lock()
        tax = json.loads((UI / "taxonomy.json").read_text("utf-8"))
        self.jobs, self.techniques = tax["jobs"], tax["techniques"]
        self.known = {t["id"] for t in self.techniques}
        if not self.file.exists():
            self.images.mkdir(parents=True, exist_ok=True)
            entries = json.loads((SAMPLES / "library.json").read_text("utf-8"))
            for f in (SAMPLES / "images").glob("*.webp"):
                shutil.copy2(f, self.images / f.name)
            write_json(self.file, entries)

    def entries(self):
        try:
            return json.loads(self.file.read_text("utf-8"))
        except ValueError as e:
            raise Oops(f"library.json is damaged ({e}). Fix or restore {self.file}") from None

    def page_data(self):
        good = [e for e in self.entries() if (self.images / f"{e['id']}.webp").exists() and (self.images / f"{e['id']}.s.webp").exists()]
        for e in good:
            e["tech"] = [t for t in e["tech"] if t in self.known]
        return {"jobs": self.jobs, "techniques": self.techniques, "images": [e for e in good if e["tech"]]}

    def clean(self, meta):
        """Check what the form sent and keep only the fields we know."""
        if not isinstance(meta, dict):
            raise Oops("The request was not understood.")
        text = lambda k, n: " ".join(str(meta.get(k) or "").split())[:n]
        out = {"title": text("title", 120), "set": meta.get("set"), "project": text("project", 120), "read": text("read", 600)}
        tech = meta.get("tech")
        if not isinstance(tech, list) or not 1 <= len(tech) <= 4 or len(set(map(str, tech))) != len(tech) or not set(map(str, tech)) <= self.known:
            raise Oops("Pick 1 to 4 techniques.")
        if not out["title"]:
            raise Oops("Give the image a title.")
        if out["set"] not in SETS:
            raise Oops("Choose whose work this is.")
        return {**out, "tech": tech}

    def new_id(self, title, taken):
        base = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
        base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")[:60].strip("-") or "image"
        i, n = base, 2
        while i in taken or (self.images / f"{i}.webp").exists():
            i, n = f"{base}-{n}", n + 1
        return i

    def add(self, data, meta):
        meta = self.clean(meta)
        try:
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
            if im.mode in ("RGBA", "LA", "P", "PA"):
                im = im.convert("RGBA")
                back = Image.new("RGBA", im.size, "white")
                back.alpha_composite(im)
                im = back
            im = im.convert("RGB")
        except Image.DecompressionBombError:
            raise Oops("That image is too large. Export a smaller copy.") from None
        except Exception:
            raise Oops("That file could not be read as an image. Try JPG, PNG or WebP.") from None
        with self.lock:
            all_ = self.entries()
            i = self.new_id(meta["title"], {e["id"] for e in all_})
            big, small = im.copy(), im.copy()
            big.thumbnail((1600, 1600), Image.LANCZOS)
            small.thumbnail((260, 260), Image.LANCZOS)
            self.images.mkdir(parents=True, exist_ok=True)
            big.save(self.images / f"{i}.webp", quality=86)
            small.save(self.images / f"{i}.s.webp", quality=80)
            all_.append({"id": i, **meta, "w": big.width, "h": big.height})
            write_json(self.file, all_)
        return i

    def edit(self, i, meta):
        meta = self.clean(meta)
        with self.lock:
            all_ = self.entries()
            e = next((e for e in all_ if e["id"] == i), None)
            if not e:
                raise Oops("That image is no longer in the library.")
            e.update(meta)
            write_json(self.file, all_)
        return i

    def remove(self, ids):
        """Take images out of the library. They go to the removed/ folder, never straight to deletion."""
        ids = set(ids)
        with self.lock:
            all_ = self.entries()
            gone = [e for e in all_ if e["id"] in ids]
            if not gone:
                raise Oops("That image is no longer in the library.")
            bin_ = self.root / "removed" / time.strftime("%Y-%m-%d %H%M%S")
            bin_.mkdir(parents=True, exist_ok=True)
            write_json(bin_ / "library.json", gone)
            write_json(self.file, [e for e in all_ if e["id"] not in ids])
            for e in gone:
                for ext in (".webp", ".s.webp"):
                    f = self.images / (e["id"] + ext)
                    if f.exists():
                        shutil.move(str(f), str(bin_ / f.name))
        return len(gone)


class App:
    def __init__(self, library=None):
        cfg = read_config()
        self.lib = Library(library or cfg.get("library") or DEFAULT_LIBRARY)
        self.rules = str(cfg.get("rules") or "")
        self.token = secrets.token_urlsafe(24)
        self.window = None

    def save_config(self, **changes):
        write_json(CONFIG, {**read_config(), **changes})

    def call(self, name, body, headers):
        if name == "add":
            return {"id": self.lib.add(body, json.loads(unquote(headers.get("X-Meta", "{}"))))}
        a = json.loads(body or b"{}")
        if not isinstance(a, dict):
            raise Oops("The request was not understood.")
        if name == "edit":
            return {"id": self.lib.edit(str(a.get("id")), a)}
        if name == "remove":
            return {"removed": self.lib.remove([str(a.get("id"))])}
        if name == "remove-samples":
            return {"removed": self.lib.remove([e["id"] for e in self.lib.entries() if e["set"] == "sample"])}
        if name == "rules":
            self.rules = str(a.get("rules") or "")[:2000]
            self.save_config(rules=self.rules)
            return {}
        if name == "open-folder":
            os.startfile(self.lib.root)
            return {}
        if name == "choose-folder":
            if not self.window:
                raise Oops("Folders can be chosen in the Eyeloom window only.")
            import webview
            got = self.window.create_file_dialog(webview.FileDialog.FOLDER)
            if not got:
                return {"changed": False}
            new = Path(got[0] if isinstance(got, (list, tuple)) else got)
            if not (new / "library.json").exists() and any(new.iterdir()):
                new = new / "Eyeloom"  # never spread files through a folder that holds other things
            self.lib = Library(new)
            self.save_config(library=str(new))
            return {"changed": True}
        raise Oops("Unknown action.")


def handler(app):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_):
            pass

        def reply(self, code, body, kind="application/json; charset=utf-8", cache="no-store"):
            if not isinstance(body, bytes):
                body = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code)
            for k, v in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", cache),
                         ("X-Content-Type-Options", "nosniff"), ("Cross-Origin-Resource-Policy", "same-origin"),
                         ("Content-Security-Policy", "default-src 'self'; img-src 'self' blob: data:; media-src blob:; style-src 'self' 'unsafe-inline'")):
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def local(self):
            """Only this PC, by name: stops other websites from reaching the app through a DNS trick."""
            return (self.headers.get("Host") or "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost")

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            if not self.local():
                return self.reply(403, {"error": "local only"})
            try:
                if path in ("/", "/index.html"):
                    page = (UI / "index.html").read_text("utf-8").replace("{{token}}", app.token).replace("{{version}}", VERSION)
                    return self.reply(200, page.encode(), TYPES[".html"])
                if path == "/data.js":
                    try:
                        d = {**app.lib.page_data(), "rules": app.rules, "folder": str(app.lib.root)}
                    except Oops as e:  # say what is wrong instead of showing an empty window
                        js = "document.body.className='broken';document.body.textContent=" + json.dumps(str(e)) + ";"
                        return self.reply(200, js.encode(), TYPES[".js"])
                    return self.reply(200, ("window.ATLAS=" + json.dumps(d, ensure_ascii=False) + ";").encode(), TYPES[".js"])
                m = re.fullmatch(r"/media/([a-z0-9-]+)(\.s)?\.webp", path)
                base, name = (app.lib.images, path[7:]) if m else (UI, path[1:])
                f = (base / name).resolve()
                if f.is_relative_to(base.resolve()) and f.is_file() and f.suffix in TYPES:
                    return self.reply(200, f.read_bytes(), TYPES[f.suffix])
                self.reply(404, {"error": "not found"})
            except Oops as e:
                self.reply(500, {"error": str(e)})

        do_HEAD = do_GET

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not self.local() or not secrets.compare_digest(self.headers.get("X-Eyeloom", ""), app.token):
                self.close_connection = True
                return self.reply(403, {"error": "Restart Eyeloom and try again."})
            if n > MAX_BYTES:
                self.close_connection = True
                return self.reply(413, {"error": "That file is larger than 80 MB."})
            body = self.rfile.read(n)
            try:
                self.reply(200, app.call(urlsplit(self.path).path.removeprefix("/api/"), body, self.headers))
            except Oops as e:
                self.reply(400, {"error": str(e)})
            except ValueError:
                self.reply(400, {"error": "The request was not understood."})
            except OSError as e:
                self.reply(500, {"error": f"Windows could not save the change: {e.strerror or e}"})

    return H


def message(text):
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, "Eyeloom", 0x10)
    else:
        print(text, file=sys.stderr)


def main(argv):
    after = lambda flag: argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else None
    folder = after("--library")
    app = App(folder)
    if folder:
        app.save_config(library=str(Path(folder).resolve()))
    port = int(after("--serve") or 0) if "--serve" in argv else 0
    server = ThreadingHTTPServer(("127.0.0.1", port), handler(app))
    server.daemon_threads = True
    url = f"http://127.0.0.1:{server.server_port}/"
    if "--serve" in argv:
        print(url, flush=True)
        return server.serve_forever()
    threading.Thread(target=server.serve_forever, daemon=True).start()

    try:
        import webview
        smoke = "--smoke" in argv
        app.window = webview.create_window("Eyeloom", url, width=1440, height=900, min_size=(780, 560), background_color="#06051A",
                                           maximized=not smoke, text_select=True)
        result = []

        def check():
            if app.window.events.loaded.wait(30):
                time.sleep(1.5)
                result.append(app.window.evaluate_js("window.ATLAS ? ATLAS.images.length + ' images, ' + document.querySelectorAll('.row').length + ' techniques' : ''"))
            app.window.destroy()

        webview.start(check if smoke else None, gui="edgechromium", icon=str(UI / "eyeloom.ico") if sys.platform != "win32" else None)
        if smoke:
            ok = bool(result and result[0])
            Path(after("--smoke") or "smoke.txt").write_text(result[0] if ok else "FAILED", "utf-8")
            return 0 if ok else 1
    except Exception as e:  # no WebView2 on this PC: the default browser works just as well
        if "--smoke" in argv:
            raise
        webbrowser.open(url)
        message(f"The Eyeloom window could not open, so it is running in your browser instead.\n\nKeep this message open while you use it. Close it to quit.\n\n({type(e).__name__})")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Oops as e:
        message(str(e))
        sys.exit(1)
