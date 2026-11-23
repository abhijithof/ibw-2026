"""IBW 2026 stage video generator - local dashboard for the stages (IBW Main Day, Institutional Forum,
Future Asset Forum): each stage's screensaver (the animated video) and background loop.

    python -I generator/server.py        then open http://localhost:5320
"""
import io
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine  # noqa: E402
import faf  # noqa: E402
import forum  # noqa: E402
from PIL import Image  # noqa: E402

PORT = int(os.environ.get("IBW_PORT", "5320"))
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
JOBS = []
JOB_LOCK = threading.Lock()
TEXT_LOCK = threading.Lock()        # one text edit (a few seconds of rendering type) at a time
PROJECTS = {p.key: p for p in (engine.PROJECT, forum.PROJECT, faf.PROJECT)}


def project(q):
    return PROJECTS.get(q.get("p", ["ibw"])[0], engine.PROJECT)


def mode_of(proj, m):
    """Screensaver / background loop; each stage lists the ones it has."""
    return m if m in proj.modes else proj.modes[0]


def list_outputs(proj):
    """Rendered videos of one project (the forum's live in a folder inside the IBW out folder)."""
    outs = []
    others = [os.path.normpath(p.out_dir) for p in PROJECTS.values() if p is not proj]
    if os.path.isdir(proj.out_dir):
        for dirpath, dirs, files in os.walk(proj.out_dir):
            dirs[:] = [d for d in dirs if d != "previews" and os.path.normpath(os.path.join(dirpath, d)) not in others]
            for f in files:
                if f.lower().endswith((".mp4", ".mov")):
                    p = os.path.join(dirpath, f)
                    outs.append({"file": os.path.relpath(p, engine.OUT_DIR).replace("\\", "/"),
                                 "size": os.path.getsize(p), "mtime": os.path.getmtime(p)})
    outs.sort(key=lambda o: o["mtime"], reverse=True)
    return outs[:30]


def state(proj, mode):
    m = proj.load()
    info = proj.info(m, mode)
    return {
        "project": proj.key,
        "projects": [{"id": p.key, "title": p.title} for p in PROJECTS.values()],
        "modes": [{"id": k, "label": engine.MODES[k]} for k in proj.modes],
        "mode": mode,
        "size": list(proj.size),
        "title": proj.title,
        "hint": proj.hint,
        "note": info["note"],
        "tiers": [{"id": t, "label": proj.labels[t], "max": proj.max(t), "previewFrame": info["tierFrames"].get(t),
                   "logos": m["tiers"][t]}
                  for t in engine.TIER_ORDER],
        "marks": info["marks"],
        "options": info.get("options", []),
        "jobs": [j.info() for j in JOBS[-6:]],
        "outputs": list_outputs(proj),
        "frames": info["frames"],
        "fps": engine.FPS,
        "formats": [{"id": k, "label": v["label"]} for k, v in engine.FORMATS.items()],
        "defaultFormats": engine.DEFAULT_FORMATS,
        "ready": info["ready"],
        "editable": mode in getattr(proj, "edit_modes", ()),      # the dashboard's edit mode
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path, download=False):
        if not os.path.isfile(path):
            return self.send(404, {"error": "not found"})
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        size = os.path.getsize(path)
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(size))
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{os.path.basename(path)}"')
        self.end_headers()
        with open(path, "rb") as f:
            shutil.copyfileobj(f, self.wfile)

    def body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    # ------------------------------------------------------------------ GET
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        p = u.path
        try:
            if p in ("/", "/index.html"):
                return self.send_file(os.path.join(WEB, "index.html"))
            proj = project(q)
            mode = mode_of(proj, q.get("m", [""])[0])
            if p == "/api/state":
                return self.send(200, state(proj, mode))
            if p == "/api/layout":
                # edit mode: the movable elements of this stage / mode and its editable text
                if not hasattr(proj, "layout_info"):
                    return self.send(200, {"editable": False})
                return self.send(200, proj.layout_info(proj.load(), mode))
            if p == "/api/still":
                n = max(0, int(q.get("frame", ["600"])[0]))
                scale = float(q.get("scale", ["0.5"])[0])     # of the output size
                img = Image.fromarray(proj.still(n, scale, mode))
                buf = io.BytesIO()
                img.save(buf, "JPEG", quality=90)
                return self.send(200, buf.getvalue(), "image/jpeg")
            if p.startswith("/logos/"):
                rel = urllib.parse.unquote(p[len("/logos/"):])
                full = os.path.normpath(os.path.join(proj.logo_dir, rel))
                if not full.startswith(os.path.normpath(proj.logo_dir)):
                    return self.send(403, {"error": "forbidden"})
                return self.send_file(full)
            if p.startswith("/out/"):
                rel = urllib.parse.unquote(p[len("/out/"):])
                full = os.path.normpath(os.path.join(engine.OUT_DIR, rel))
                if not full.startswith(os.path.normpath(engine.OUT_DIR)):
                    return self.send(403, {"error": "forbidden"})
                return self.send_file(full, download="dl" in q)
            return self.send(404, {"error": "not found"})
        except (ConnectionError, BrokenPipeError):
            pass
        except Exception as e:
            return self.send(500, {"error": str(e)})

    # ------------------------------------------------------------------ POST
    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        p = u.path
        proj = project(q)
        try:
            if p == "/api/upload":
                tier = q.get("tier", [""])[0]
                if tier not in engine.TIER_ORDER:
                    return self.send(400, {"error": "unknown tier"})
                name = urllib.parse.unquote(self.headers.get("X-Filename", "logo.png"))
                lg = engine.process_upload(self.body(), name, proj.logo_dir)
                m = proj.load()
                m["tiers"][tier].append(lg)
                proj.save(m)
                warn = None
                if len(m["tiers"][tier]) > proj.max(tier):
                    warn = f"{proj.labels[tier]} shows at most {proj.max(tier)} logos; extras are ignored."
                return self.send(200, {"logo": lg, "warning": warn})
            if p == "/api/update":
                d = json.loads(self.body())
                m = proj.load()
                tier, i, lg = engine.find_logo(m, d["id"])
                if lg is None:
                    return self.send(404, {"error": "logo not found"})
                if "scale" in d:
                    lg["scale"] = max(0.3, min(2.0, float(d["scale"])))
                if "mode" in d and d["mode"] in ("white", "original"):
                    lg["mode"] = d["mode"]
                if "name" in d:
                    lg["name"] = str(d["name"])[:80]
                proj.save(m)
                return self.send(200, {"ok": True})
            if p == "/api/option":
                # reel-wide switches, e.g. the forum's background pattern
                d = json.loads(self.body())
                if not hasattr(proj, "set_option"):
                    return self.send(400, {"error": "this reel has no options"})
                proj.set_option(d.get("id"), bool(d.get("on")))
                return self.send(200, {"ok": True})
            if p == "/api/arrange":
                # {"tiers": {"title": [ids...], ...}} - order and tier membership
                d = json.loads(self.body())
                m = proj.load()
                by_id = {lg["id"]: lg for t in engine.TIER_ORDER for lg in m["tiers"][t]}
                new = {t: [by_id[i] for i in d["tiers"].get(t, []) if i in by_id] for t in engine.TIER_ORDER}
                placed = {lg["id"] for t in new for lg in new[t]}
                for t in engine.TIER_ORDER:          # never lose a logo
                    new[t] += [lg for lg in m["tiers"][t] if lg["id"] not in placed]
                m["tiers"] = new
                proj.save(m)
                return self.send(200, {"ok": True})
            if p == "/api/delete":
                d = json.loads(self.body())
                m = proj.load()
                tier, i, lg = engine.find_logo(m, d["id"])
                if lg is None:
                    return self.send(404, {"error": "logo not found"})
                m["tiers"][tier].pop(i)
                proj.save(m)
                trash = os.path.join(proj.logo_dir, "deleted")
                os.makedirs(trash, exist_ok=True)
                for f in os.listdir(os.path.join(proj.logo_dir, "files")):
                    if f.startswith(lg["id"]):
                        shutil.move(os.path.join(proj.logo_dir, "files", f), os.path.join(trash, f))
                return self.send(200, {"ok": True})
            if p == "/api/clear":
                d = json.loads(self.body())
                m = proj.load()
                if d.get("tier") not in engine.TIER_ORDER:
                    return self.send(400, {"error": "unknown tier"})
                removed = m["tiers"][d["tier"]]
                m["tiers"][d["tier"]] = []
                proj.save(m)
                trash = os.path.join(proj.logo_dir, "deleted")
                os.makedirs(trash, exist_ok=True)
                ids = {lg["id"] for lg in removed}
                for f in os.listdir(os.path.join(proj.logo_dir, "files")):
                    if f.split("_")[0].split(".")[0] in ids:
                        shutil.move(os.path.join(proj.logo_dir, "files", f), os.path.join(trash, f))
                return self.send(200, {"ok": True, "removed": len(removed)})
            if p == "/api/layout":
                # {"id", "dx", "dy", "k"} moves / sizes one element; {"reset": id | "all"} puts it back
                d = json.loads(self.body())
                if not hasattr(proj, "set_layout"):
                    return self.send(400, {"error": "this stage has no edit mode"})
                if "reset" in d:
                    proj.reset_layout(None if d["reset"] == "all" else str(d["reset"]))
                else:
                    proj.set_layout(str(d.get("id")), d.get("dx"), d.get("dy"), d.get("k"))
                return self.send(200, {"ok": True})
            if p == "/api/text":
                # {"values": {text id: words}}: rendered again in the stage's type (a few seconds)
                d = json.loads(self.body())
                if not hasattr(proj, "set_text"):
                    return self.send(400, {"error": "this stage has no edit mode"})
                with JOB_LOCK:
                    if any(j.state in ("queued", "rendering") for j in JOBS):
                        return self.send(409, {"error": "Wait for the render to finish before changing text."})
                if not TEXT_LOCK.acquire(blocking=False):
                    return self.send(409, {"error": "A text change is already being applied."})
                try:
                    proj.set_text(d.get("values") or {})
                except ValueError as e:
                    return self.send(400, {"error": str(e)})
                finally:
                    TEXT_LOCK.release()
                return self.send(200, {"ok": True})
            if p == "/api/render":
                d = json.loads(self.body() or b"{}")
                with JOB_LOCK:
                    if any(j.state in ("queued", "rendering") for j in JOBS):
                        return self.send(409, {"error": "A render is already running."})
                    if TEXT_LOCK.locked():
                        return self.send(409, {"error": "A text change is being applied; render in a moment."})
                    job = proj.job(bool(d.get("preview")), d.get("formats"), mode_of(proj, d.get("mode")))
                    JOBS.append(job)
                threading.Thread(target=job.run, daemon=True).start()
                return self.send(200, job.info())
            if p == "/api/open-folder":
                d = json.loads(self.body() or b"{}")
                os.makedirs(engine.OUT_DIR, exist_ok=True)
                os.makedirs(proj.out_dir, exist_ok=True)
                target = os.path.normpath(os.path.join(engine.OUT_DIR, d.get("file", "")))
                if not d.get("file") or not target.startswith(os.path.normpath(engine.OUT_DIR)) or not os.path.exists(target):
                    target = proj.out_dir
                if os.path.isfile(target):
                    subprocess.Popen(["explorer", "/select,", target])
                else:
                    os.startfile(target)
                return self.send(200, {"ok": True})
            return self.send(404, {"error": "not found"})
        except Exception as e:
            return self.send(500, {"error": str(e)})


def main():
    os.makedirs(engine.LOGO_DIR, exist_ok=True)
    os.makedirs(engine.OUT_DIR, exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://localhost:{PORT}"
    print(f"IBW reel generator running at {url}  (Ctrl+C to stop)", flush=True)
    if "--no-browser" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
