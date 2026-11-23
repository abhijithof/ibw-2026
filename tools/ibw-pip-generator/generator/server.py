"""IBW 2026 PIP card generator - local dashboard.

    python generator/server.py        then open http://localhost:5330
"""
import csv
import hashlib
import hmac
import io
import json
import mimetypes
import os
import queue
import re
import secrets
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import urllib.request
import uuid
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import template as T  # noqa: E402

ROOT = T.ROOT
WEB = Path(__file__).resolve().parent / "web"
DATA = ROOT / "data" / "speakers.json"
SESSIONS = ROOT / "data" / "sessions.json"
SETTINGS = ROOT / "data" / "settings.json"
AUTH = ROOT / "data" / "auth.json"  # the public link's password (salted hash) and cookie key
AUTH_DAYS = 30
PHOTOS = ROOT / "photos"
PORT = int(os.environ.get("PIP_PORT", "5330"))
PACKAGE = Path.home() / "Downloads" / "IBW2026_PIP_Sessions"
PACKAGE_LOG = ROOT / "work" / "package.log"
IMG_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff", ".heic", ".avif")
# hold_events: events whose wall design hasn't been supplied yet: listed, but not packaged
DEFAULT_SETTINGS = {"codex_model": "gpt-5.6-luna", "codex_effort": "low", "default_mode": "chatgpt", "scale": 2,
                    "hold_events": []}  # events whose walls are left out of the package (design pending)
# event = brand: blank is the IBW main stage, "IIF" the Institutional Forum (Eon), "FAF" the Future Asset Forum.
# no "screen": IIF sessions always export both walls (layouts.variants)
# speaker_text: {speaker id: {"designation", "company"}}, this wall's own wording (the agenda words a person differently
# in different sessions); the speaker's own fields stay as they are everywhere else
SESSION_FIELDS = ("title", "speakers", "event", "stage", "group", "seq", "time", "format", "speaker_text")

class DataLock:
    """Re-entrant lock that also holds a lock file, so the dashboard and scripts that import this module
    (export_walls, batch jobs) never interleave a load-modify-save on data/*.json."""
    def __init__(self):
        self._rlock, self._depth, self._fh = threading.RLock(), 0, None

    def __enter__(self):
        self._rlock.acquire()
        if self._depth == 0:
            DATA.parent.mkdir(exist_ok=True)
            self._fh = open(DATA.parent / ".lock", "a+b")
            if os.name == "nt":
                import msvcrt
                self._fh.seek(0)
                while True:
                    try:
                        msvcrt.locking(self._fh.fileno(), msvcrt.LK_LOCK, 1)
                        break
                    except OSError:  # LK_LOCK gives up after ~10 s; keep waiting
                        pass
            else:
                import fcntl
                fcntl.flock(self._fh, fcntl.LOCK_EX)
        self._depth += 1
        return self

    def __exit__(self, *exc):
        self._depth -= 1
        if self._depth == 0:
            if os.name == "nt":
                import msvcrt
                self._fh.seek(0)
                msvcrt.locking(self._fh.fileno(), msvcrt.LK_UNLCK, 1)
            self._fh.close()
            self._fh = None
        self._rlock.release()


LOCK = DataLock()
PHOTO_Q = queue.Queue()
RENDER_Q = queue.Queue()
EXPORTS = []
PACKAGE_JOB = {"proc": None, "t": 0}


# ---------- storage ----------
def load():
    with LOCK:
        return json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else []


def save(speakers):
    with LOCK:
        DATA.parent.mkdir(exist_ok=True)
        tmp = DATA.with_suffix(".tmp")
        tmp.write_text(json.dumps(speakers, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, DATA)


def load_sessions():
    with LOCK:
        return json.loads(SESSIONS.read_text(encoding="utf-8")) if SESSIONS.exists() else []


def save_sessions(sessions):
    with LOCK:
        SESSIONS.parent.mkdir(exist_ok=True)
        tmp = SESSIONS.with_suffix(".tmp")
        tmp.write_text(json.dumps(sessions, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, SESSIONS)


def new_session(title="", speakers=None, event=None):
    se = {"id": uuid.uuid4().hex[:10], "title": title, "speakers": list(speakers or []), "created": time.time()}
    if event:
        se["event"] = event
    with LOCK:
        all_ = load_sessions()
        all_.append(se)
        save_sessions(all_)
    return se


def session_speakers(se, by_id=None):
    by_id = by_id or {s["id"]: s for s in load()}
    text = se.get("speaker_text") or {}
    return [dict(by_id[i], **text.get(i, {})) for i in se.get("speakers", []) if i in by_id]


def settings():
    s = dict(DEFAULT_SETTINGS)
    if SETTINGS.exists():
        s.update(json.loads(SETTINGS.read_text(encoding="utf-8")))
    return s


def data_version():
    """Changes whenever anything (dashboard or a script) writes speakers, sessions, settings or a cut-out."""
    return "-".join(str(f.stat().st_mtime_ns) if f.exists() else "0"
                    for f in (DATA, SESSIONS, SETTINGS, ROOT / "cutouts", PHOTOS))


def hold_events():
    return set(settings().get("hold_events") or [])


def get(sid):
    return next((s for s in load() if s["id"] == sid), None)


def update(sid, **fields):
    with LOCK:
        sp = load()
        for s in sp:
            if s["id"] == sid:
                s.update(fields)
                save(sp)
                return s
    return None


def new_speaker(name="", designation="", company=""):
    s = settings()
    sp = {"id": uuid.uuid4().hex[:10], "name": name, "designation": designation, "company": company,
          "sizes": list(T.SIZES), "mode": s["default_mode"], "bw": True, "extra": "", "adjust": {},
          "photo": None, "photo_ready": False, "status": "no photo", "busy": False, "created": time.time()}
    with LOCK:
        all_ = load()
        all_.append(sp)
        save(all_)
    return sp


def photo_meta(sid):
    p = ROOT / "cutouts" / f"{sid}.json"
    return json.loads(p.read_text()) if p.exists() else None


def other_photos(sp):
    """Earlier photos kept in photos/<id>/ plus the speaker's form upload (photos/form/<id>.*), newest first."""
    files = [f for f in (PHOTOS / sp["id"]).glob("*") if f.suffix.lower() in IMG_EXT]
    if sp.get("source") != "speaker form":  # otherwise it's the photo in use already
        files += [f for f in (PHOTOS / "form").glob(f"{sp['id']}.*") if f.suffix.lower() in IMG_EXT]
    cur = sp.get("photo")
    files = [f for f in files if f.relative_to(ROOT).as_posix() != cur]
    return [{"path": f.relative_to(ROOT).as_posix(), "label": "speaker form" if f.parent.name == "form" else
             "web pick" if f.stem.startswith("web_") else time.strftime("%d %b %H:%M", time.localtime(f.stat().st_mtime))}
            for f in sorted(files, key=lambda f: -f.stat().st_mtime)]


def package_status():
    proc = PACKAGE_JOB["proc"]
    if not proc:
        return None
    lines = PACKAGE_LOG.read_text(encoding="utf-8", errors="replace").strip().splitlines() if PACKAGE_LOG.exists() else []
    code = proc.poll()
    return {"running": code is None, "ok": code == 0, "last": lines[-1] if lines else "starting...", "t": PACKAGE_JOB["t"]}


def start_package():
    """scripts/export_walls.py in the background: renders the non-held walls into ~/Downloads/IBW2026_PIP_Sessions."""
    if PACKAGE_JOB["proc"] and PACKAGE_JOB["proc"].poll() is None:
        raise RuntimeError("Packaging is already running.")
    PACKAGE_LOG.parent.mkdir(exist_ok=True)
    log = open(PACKAGE_LOG, "w", encoding="utf-8")
    PACKAGE_JOB["proc"] = subprocess.Popen([sys.executable, "-u", str(ROOT / "scripts" / "export_walls.py")], cwd=str(ROOT),
                                           stdout=log, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    PACKAGE_JOB["t"] = time.time()


def state():
    sp = load()
    for s in sp:
        s["meta"] = photo_meta(s["id"]) if s.get("photo_ready") else None
        s["photos"] = other_photos(s)
    import photo
    tpl = {k: {"w": t.w, "h": t.h, "d": t.d, "face_h": t.face_h, "face_cx": t.face_cx, "face_cy": t.face_cy,
               "label": T.LABELS[k]} for k, t in T.templates().items()}
    import layouts as L
    sessions = load_sessions()
    ids, held = {s["id"] for s in sp}, hold_events()
    for se in sessions:
        n = len([i for i in se.get("speakers", []) if i in ids])
        se["brand"] = L.brand_of(se)
        se["layout"] = L.layout_key(se, n)
        se["layout_label"] = L.session_label(se, n)
        lay = L.layout(se["layout"])
        se["size"] = [lay.w, lay.h]
        se["held"] = se.get("event") in held
        if se["held"]:  # their wall design isn't in yet; scripts/export_walls.py skips them
            se["layout_label"] = f"{se['event']}: design pending · {se['layout_label']}"
    return {"speakers": sp, "sessions": sessions, "templates": tpl, "settings": settings(), "codex": bool(photo.codex_bin()),
            "brands": L.BRANDS, "designed": sorted(L.DESIGNED),
            "exports": EXPORTS[-8:], "photo_queue": PHOTO_Q.qsize(), "package": package_status(), "package_dir": str(PACKAGE)}


# ---------- workers ----------
def photo_worker():
    import photo
    while True:
        sid = PHOTO_Q.get()
        sp = get(sid)
        if not sp or not sp.get("photo"):
            continue
        # a retry after a failed run (e.g. the cut-out ran out of GPU memory) keeps a ChatGPT result made since the
        # photo was added rather than paying for a new one (photo.process checks the result is newer than the photo)
        reuse = bool(sp.get("retry"))
        try:
            update(sid, busy=True, status="ChatGPT is enhancing the photo..." if sp["mode"] == "chatgpt" else "Cutting out...")
            photo.process(sid, ROOT / sp["photo"], sp["mode"], sp.get("bw", True), sp.get("extra", ""), settings(),
                          log=lambda m: update(sid, status=m), reuse=reuse)
            update(sid, busy=False, photo_ready=True, status="ready", photo_v=time.time(), retry=False)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            update(sid, busy=False, status=f"error: {e}")


def render_worker():
    import render
    r = None
    while True:
        job = RENDER_Q.get()
        try:
            if r is None:
                r = render.Renderer()
            job["status"] = "rendering"
            if job.get("kind") == "sessions":
                by_id = {s["id"]: s for s in load()}
                for i, se in enumerate(load_sessions(), 1):
                    if se["id"] not in job["ids"]:
                        continue
                    for _, f in r.export_session(se, session_speakers(se, by_id), i, job["scale"]):
                        job["files"].append(str(f.relative_to(ROOT / "out")).replace("\\", "/"))
                    job["done"] += 1
                job["status"] = "done"
                continue
            for sid in job["ids"]:
                sp = get(sid)
                if not sp:
                    continue
                sizes = job.get("sizes") or sp.get("sizes") or T.SIZES
                for f in r.export(sp, sizes, job["scale"]):
                    job["files"].append(str(f.relative_to(ROOT / "out")).replace("\\", "/"))
                job["done"] += 1
            job["status"] = "done"
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            job["status"] = f"error: {e}"
            try:
                r.close()
            except Exception:  # noqa: BLE001
                pass
            r = None


def queue_photo(sid):
    sp = get(sid) or {}
    update(sid, busy=True, status="queued", retry=str(sp.get("status") or "").startswith("error"))
    PHOTO_Q.put(sid)


def store_photo(sid, data, filename, mode=None, source="dashboard"):
    ext = (Path(filename).suffix or ".jpg").lower()
    if ext not in IMG_EXT:
        ext = ".jpg"
    d = PHOTOS / sid
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("original.*"):  # kept as prev-<time>.* so it can be switched back from the dashboard
        stamp, n = time.strftime('%Y%m%d-%H%M%S', time.localtime(old.stat().st_mtime)), 0
        while (d / f"prev-{stamp}{f'-{n}' if n else ''}{old.suffix}").exists():
            n += 1
        old.rename(d / f"prev-{stamp}{f'-{n}' if n else ''}{old.suffix}")
    (d / f"original{ext}").write_bytes(data)
    fields = {"photo": f"photos/{sid}/original{ext}", "adjust": {}, "source": source}
    if mode:
        fields["mode"] = mode
    update(sid, **fields)
    queue_photo(sid)


def name_from_file(fn):
    stem = Path(fn).stem
    stem = re.sub(r"[_\-.]+", " ", stem)
    stem = re.sub(r"\s+", " ", stem).strip()
    return stem.title()


def _key(k):
    return re.sub(r"[^a-z]", "", (k or "").lower())


def _pick(r, *names):
    for n in names:
        if r.get(n):
            return r[n]
    return ""


NAME_COLS = ("name", "speaker", "speakername", "fullname", "speakers", "speakernames")
DESIG_COLS = ("designation", "title", "role", "position", "jobtitle")
ORG_COLS = ("company", "org", "organisation", "organization", "companyname")
PHOTO_COLS = ("photo", "image", "photourl", "headshot", "picture")
SESSION_COLS = ("session", "sessionname", "sessiontitle", "sessiontopic", "topic", "panel", "panelname", "talk", "talktitle")


def _norm_name(n):
    return re.sub(r"\s+", " ", (n or "").strip().lower())


def import_csv(text):
    """Speakers CSV: name, designation/title, company/org, photo (path or URL).
    With a session column it's a sessions CSV (see import_sessions). -> {"added", "sessions"}."""
    rows = [{_key(k): (v or "").strip() for k, v in row.items() if k} for row in csv.DictReader(io.StringIO(text))]
    if rows and any(c in rows[0] for c in SESSION_COLS):
        return import_sessions(rows)
    n = 0
    for r in rows:
        name = _pick(r, *NAME_COLS)
        if not name:
            continue
        find_or_add_speaker(name, _pick(r, *DESIG_COLS), _pick(r, *ORG_COLS), _pick(r, *PHOTO_COLS))
        n += 1
    return {"added": n, "sessions": 0}


def find_or_add_speaker(name, desig="", org="", photo_src=""):
    """Existing speaker with the same name (blank fields filled in), or a new one. -> speaker id."""
    with LOCK:
        all_ = load()
        hit = next((s for s in all_ if _norm_name(s.get("name")) == _norm_name(name)), None)
        if hit:
            if desig and not hit.get("designation"):
                hit["designation"] = desig
            if org and not hit.get("company"):
                hit["company"] = org
            save(all_)
            sid, has_photo = hit["id"], bool(hit.get("photo"))
        else:
            sid, has_photo = new_speaker(name, desig, org)["id"], False
    if photo_src and not has_photo:
        fetch_photo(sid, photo_src)
    return sid


def fetch_photo(sid, src):
    """Photo from a local path or URL into the speaker's photo slot (queued for processing)."""
    try:
        if src.startswith("http"):
            req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=30).read()
            store_photo(sid, data, urllib.parse.urlparse(src).path or "photo.jpg")
        elif Path(src).exists():
            store_photo(sid, Path(src).read_bytes(), src)
    except Exception as e:  # noqa: BLE001
        update(sid, status=f"error: photo download failed ({e})")


def import_sessions(rows):
    """One row per speaker with a session column (rows sharing a session are grouped, in file order), or one
    row per session with several names in the name column separated by ; or new lines (or commas)."""
    sessions = load_sessions()
    by_title = {_norm_name(se["title"]): se for se in sessions}
    touched, n_sp = [], 0
    for r in rows:
        title = _pick(r, *SESSION_COLS)
        if not title:
            continue
        se = by_title.get(_norm_name(title))
        if not se:
            se = {"id": uuid.uuid4().hex[:10], "title": title, "speakers": [], "created": time.time()}
            sessions.append(se)
            by_title[_norm_name(title)] = se
        if se not in touched:
            touched.append(se)
        names = _pick(r, *NAME_COLS)
        parts = [x.strip() for x in re.split(r"[;\n]+", names) if x.strip()]
        if len(parts) == 1 and "," in parts[0] and not _pick(r, *DESIG_COLS):
            parts = [x.strip() for x in parts[0].split(",") if x.strip()]
        single = len(parts) == 1
        for nm in parts:
            sid = find_or_add_speaker(nm, _pick(r, *DESIG_COLS) if single else "", _pick(r, *ORG_COLS) if single else "",
                                      _pick(r, *PHOTO_COLS) if single else "")
            if sid not in se["speakers"]:
                se["speakers"].append(sid)
                n_sp += 1
    save_sessions(sessions)
    return {"added": n_sp, "sessions": len(touched)}


# ---------- http ----------
def _pw_hash(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000).hex()


def set_password(pw):
    """New password for the public link; a new cookie key too, so every device has to log in again."""
    salt = secrets.token_hex(16)
    AUTH.parent.mkdir(exist_ok=True)
    AUTH.write_text(json.dumps({"salt": salt, "hash": _pw_hash(pw, salt), "key": secrets.token_hex(32)}), encoding="utf-8")


def check_password(pw):
    a = json.loads(AUTH.read_text(encoding="utf-8")) if AUTH.exists() else None
    return bool(a) and hmac.compare_digest(_pw_hash(pw or "", a["salt"]), a["hash"])


def auth_token():
    """The login cookie's value: changes with the password, so a changed password logs everyone out."""
    a = json.loads(AUTH.read_text(encoding="utf-8")) if AUTH.exists() else None
    return hmac.new(bytes.fromhex(a["key"]), a["hash"].encode(), "sha256").hexdigest() if a else None


LOGIN_PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>IBW PIP Generator</title><style>
body{margin:0;min-height:100vh;display:grid;place-items:center;background:#141414;color:#eee;font:15px system-ui,sans-serif}
form{width:min(320px,calc(100vw - 32px));display:grid;gap:12px}
h1{font-size:18px;margin:0 0 4px}input,button{font:inherit;padding:10px 12px;border-radius:8px;border:1px solid #444}
input{background:#1f1f1f;color:#eee}button{background:#e8e8e8;color:#111;border:0;font-weight:600;cursor:pointer}
p{margin:0;color:#f88;min-height:1.2em;font-size:13px}</style></head><body>
<form id="f"><h1>IBW PIP Generator</h1><input id="pw" type="password" placeholder="Password" autocomplete="current-password" autofocus>
<button>Log in</button><p id="e"></p></form><script>
f.onsubmit=async ev=>{ev.preventDefault();e.textContent='';
const r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password:pw.value})});
if(r.ok)location.reload();else{e.textContent='Wrong password';pw.select();}};
</script></body></html>"""


def folder_target(b):
    """The output folder an "Open folder" button means: a speaker's, the Sessions one or the hand-off package."""
    target = ROOT / "out"
    if b.get("name"):
        import render
        target = target / render.safe(b["name"])
    if b.get("sessions"):
        target = target / "Sessions"
    if b.get("package"):
        target = PACKAGE
    return target


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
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

    def _file(self, path):
        path = Path(path)
        if not path.is_file():
            return self._send(404, {"error": "not found"})
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self._send(200, path.read_bytes(), ctype)

    def _local(self):
        """Opened on this PC itself (localhost). Tailscale serve/Funnel also connect from 127.0.0.1, but add
        X-Forwarded-For, so the link always gets the login."""
        return self.client_address[0] in ("127.0.0.1", "::1") and not self.headers.get("X-Forwarded-For")

    def _authed(self):
        if self._local():
            return True
        tok = auth_token()
        m = re.search(r"(?:^|;\s*)pip_auth=([0-9a-f]+)", self.headers.get("Cookie") or "")
        return bool(tok and m and hmac.compare_digest(m.group(1), tok))

    def _login_cookie(self):
        secure = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
        return {"Set-Cookie": f"pip_auth={auth_token()}; Path=/; Max-Age={AUTH_DAYS * 86400}; HttpOnly; SameSite=Lax{secure}"}

    def _gate(self, p):
        """True when the request may go on; otherwise answers it (login page, login, or 401)."""
        if p == "/api/login" and self.command == "POST":
            if check_password(self._json().get("password")):
                self._send(200, {"ok": True}, extra=self._login_cookie())
            else:
                time.sleep(1)  # slows down guessing
                self._send(401, {"error": "wrong password"})
            return False
        if p == "/api/logout" and self.command == "POST":
            self._send(200, {"ok": True}, extra={"Set-Cookie": "pip_auth=; Path=/; Max-Age=0"})
            return False
        if self._authed():
            return True
        if p in ("/", "/index.html"):
            self._send(200, LOGIN_PAGE, "text/html; charset=utf-8")
        else:
            self._send(401, {"error": "login needed"})
        return False

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def _json(self):
        b = self._body()
        return json.loads(b) if b else {}

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p, q = urllib.parse.unquote(u.path), urllib.parse.parse_qs(u.query)
        if not self._gate(p):
            return
        if p in ("/", "/index.html"):
            return self._file(WEB / "index.html")
        if p.startswith("/web/"):
            target = (WEB / p[5:]).resolve()  # the link is public (Tailscale Funnel): nothing outside web/
            if WEB.resolve() not in target.parents:
                return self._send(403, {"error": "forbidden"})
            return self._file(target)
        if p == "/font.ttf":
            return self._file(T.FONT_FILE)
        if p == "/api/version":
            return self._send(200, {"v": data_version(), "package": bool(PACKAGE_JOB["proc"] and PACKAGE_JOB["proc"].poll() is None)})
        if p == "/api/state":
            return self._send(200, state())
        m = re.match(r"^/api/svg/(\w+)/(small|medium|large)$", p)
        if m:
            sid, key = m.groups()
            sp = get(sid)
            if not sp:
                return self._send(404, {"error": "no speaker"})
            t = T.templates()[key]
            meta = photo_meta(sid) if sp.get("photo_ready") else None
            href = box = None
            if meta:
                import render
                box = render.photo_box(sp, key, meta)
                href = f"/cutouts/{sid}_view.png?v={int(meta.get('t', 0))}"
            return self._send(200, t.svg(sp, href, box), "image/svg+xml")
        m = re.match(r"^/api/wall/(\w+)$", p)
        if m:
            se = next((x for x in load_sessions() if x["id"] == m.group(1)), None)
            if not se:
                return self._send(404, {"error": "no session"})
            import render
            if "screen" in q:  # one of an IIF session's two walls
                se = dict(se, screen=q["screen"][0] == "1")
            _, svg = render.wall_svg(se, session_speakers(se), preview=True)
            return self._send(200, svg, "image/svg+xml")
        for prefix in ("/cutouts/", "/photos/", "/work/", "/out/"):
            if p.startswith(prefix):
                target = (ROOT / p.lstrip("/")).resolve()
                if ROOT.resolve() in target.parents:
                    return self._file(target)
                return self._send(403, {"error": "forbidden"})
        if p == "/api/zip" and q.get("job"):
            job = next((j for j in EXPORTS if j["id"] == q["job"][0]), None)
            if not job:
                return self._send(404, {"error": "no export"})
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
                for f in job["files"]:
                    z.write(ROOT / "out" / f, f)
            return self._send(200, buf.getvalue(), "application/zip",
                              {"Content-Disposition": 'attachment; filename="IBW2026_PIP_Sessions.zip"'})
        if p == "/api/folder.zip":  # "Open folder" from another computer: the same folder as a download
            target = folder_target({k: v[0] for k, v in q.items()})
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
                for f in sorted(target.rglob("*")) if target.is_dir() else []:
                    if f.is_file():
                        z.write(f, f"{target.name}/{f.relative_to(target).as_posix()}")
            return self._send(200, buf.getvalue(), "application/zip",
                              {"Content-Disposition": f'attachment; filename="{target.name}.zip"'})
        if p == "/api/zip":
            ids = (q.get("ids") or [""])[0].split(",")
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
                import render
                for sp in load():
                    if sp["id"] in ids:
                        folder = ROOT / "out" / render.safe(sp.get("name") or sp["id"])
                        for f in sorted(folder.glob("*.png")):
                            z.write(f, f"{folder.name}/{f.name}")
            return self._send(200, buf.getvalue(), "application/zip",
                              {"Content-Disposition": 'attachment; filename="IBW2026_PIP_Cards.zip"'})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        p, q = urllib.parse.unquote(u.path), urllib.parse.parse_qs(u.query)
        if not self._gate(p):
            return
        try:
            if p == "/api/password":  # Settings > Change password
                pw = (self._json().get("password") or "").strip()
                if len(pw) < 8:
                    return self._send(400, {"error": "use at least 8 characters"})
                set_password(pw)
                return self._send(200, {"ok": True}, extra=self._login_cookie())  # keeps this device logged in
            if p == "/api/speakers":
                b = self._json()
                return self._send(200, new_speaker(b.get("name", ""), b.get("designation", ""), b.get("company", "")))
            if p == "/api/speakers/from-photo":  # drop photos on the list: one new speaker per file
                fn = urllib.parse.unquote(self.headers.get("X-Filename", "photo.jpg"))
                sp = new_speaker(name_from_file(fn))
                store_photo(sp["id"], self._body(), fn)
                return self._send(200, get(sp["id"]))
            m = re.match(r"^/api/speakers/(\w+)(?:/([\w-]+))?$", p)
            if m:
                sid, action = m.groups()
                if not get(sid):
                    return self._send(404, {"error": "no speaker"})
                if action is None:
                    b = self._json()
                    allowed = {k: b[k] for k in ("name", "designation", "company", "sizes", "mode", "bw", "extra", "adjust") if k in b}
                    return self._send(200, update(sid, **allowed))
                if action == "delete":
                    with LOCK:
                        save([s for s in load() if s["id"] != sid])
                        sessions = load_sessions()
                        for se in sessions:
                            se["speakers"] = [i for i in se["speakers"] if i != sid]
                        save_sessions(sessions)
                    return self._send(200, {"ok": True})
                if action == "photo":
                    fn = urllib.parse.unquote(self.headers.get("X-Filename", "photo.jpg"))
                    store_photo(sid, self._body(), fn, (q.get("mode") or [None])[0])
                    return self._send(200, get(sid))
                if action == "photo-url":
                    url = (self._json().get("url") or "").strip()
                    if not url.startswith("http"):
                        return self._send(400, {"error": "That isn't a web link (it should start with http)."})
                    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                    data = urllib.request.urlopen(req, timeout=30).read()
                    store_photo(sid, data, urllib.parse.urlparse(url).path or "photo.jpg")
                    return self._send(200, get(sid))
                if action == "use-photo":  # switch back to an earlier photo or the form upload
                    src = (ROOT / self._json().get("path", "")).resolve()
                    if PHOTOS.resolve() not in src.parents or not src.is_file():
                        return self._send(400, {"error": "Photo not found."})
                    data = src.read_bytes()
                    store_photo(sid, data, src.name, source="speaker form" if src.parent.name == "form" else "dashboard")
                    if src.stem.startswith("prev-") and src.exists() and src.read_bytes() == data:
                        src.unlink()  # it is the original again; the photo it replaced is now the newest prev-*
                    return self._send(200, get(sid))
                if action == "reprocess":
                    b = self._json()
                    fields = {k: b[k] for k in ("mode", "bw", "extra") if k in b}
                    if fields:
                        update(sid, **fields)
                    if not get(sid).get("photo"):
                        return self._send(400, {"error": "Add a photo first."})
                    queue_photo(sid)
                    return self._send(200, get(sid))
            if p == "/api/sessions":
                b = self._json()
                return self._send(200, new_session(b.get("title", ""), b.get("speakers"), b.get("event")))
            if p == "/api/sessions/bulk":  # same field values on every ticked session (e.g. event)
                b = self._json()
                fields = {k: b[k] for k in ("event", "stage", "group") if k in b}
                with LOCK:
                    sessions = load_sessions()
                    for se in sessions:
                        if se["id"] in b.get("ids", []):
                            se.update(fields)
                            if not se.get("event"):
                                se.pop("event", None)
                    save_sessions(sessions)
                return self._send(200, {"ok": True})
            if p == "/api/package":
                start_package()
                return self._send(200, package_status())
            if p == "/api/sessions/export":
                b = self._json()
                ids = [i for i in b.get("ids", []) if any(x["id"] == i for x in load_sessions())]
                if not ids:
                    return self._send(400, {"error": "No sessions to export."})
                job = {"id": uuid.uuid4().hex[:8], "kind": "sessions", "ids": ids, "scale": int(b.get("scale", 1)),
                       "status": "queued", "done": 0, "total": len(ids), "files": [], "t": time.time()}
                EXPORTS.append(job)
                RENDER_Q.put(job)
                return self._send(200, job)
            m = re.match(r"^/api/sessions/(\w+)(?:/([\w-]+))?$", p)
            if m:
                xid, action = m.groups()
                b = self._json()
                if action == "add-speaker" and not b.get("id"):  # by name: existing speaker or a new one
                    b["id"] = find_or_add_speaker(b.get("name", "").strip())
                with LOCK:
                    sessions = load_sessions()
                    se = next((x for x in sessions if x["id"] == xid), None)
                    if not se:
                        return self._send(404, {"error": "no session"})
                    if action == "delete":
                        save_sessions([x for x in sessions if x["id"] != xid])
                        return self._send(200, {"ok": True})
                    if action == "add-speaker":
                        if b["id"] not in se["speakers"]:
                            se["speakers"].append(b["id"])
                    elif action is None:
                        se.update({k: b[k] for k in SESSION_FIELDS if k in b})
                        if "seq" in b:
                            se["seq"] = int(b["seq"]) if str(b["seq"]).strip().isdigit() else None
                        if not se.get("event"):
                            se.pop("event", None)
                    save_sessions(sessions)
                    return self._send(200, se)
            if p == "/api/export":
                b = self._json()
                ids = [i for i in b.get("ids", []) if (get(i) or {}).get("name")]
                if not ids:
                    return self._send(400, {"error": "Nothing to export (speakers need at least a name)."})
                job = {"id": uuid.uuid4().hex[:8], "ids": ids, "sizes": b.get("sizes"), "scale": int(b.get("scale", 2)),
                       "status": "queued", "done": 0, "total": len(ids), "files": [], "t": time.time()}
                EXPORTS.append(job)
                RENDER_Q.put(job)
                return self._send(200, job)
            if p == "/api/import":
                return self._send(200, import_csv(self._body().decode("utf-8-sig")))
            if p == "/api/settings":
                b = self._json()
                s = settings()
                s.update({k: b[k] for k in DEFAULT_SETTINGS if k in b})
                if isinstance(s.get("hold_events"), str):
                    s["hold_events"] = [x.strip() for x in s["hold_events"].split(",") if x.strip()]
                SETTINGS.parent.mkdir(exist_ok=True)
                SETTINGS.write_text(json.dumps(s, indent=1), encoding="utf-8")
                return self._send(200, s)
            if p == "/api/open":  # opens Explorer on this PC: only from the PC itself
                if not self._local():
                    return self._send(403, {"error": "only on the PC"})
                target = folder_target(self._json())
                target.mkdir(parents=True, exist_ok=True)
                os.startfile(str(target))
                return self._send(200, {"ok": True})
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            return self._send(500, {"error": str(e)})
        self._send(404, {"error": "not found"})


def main():
    # anything that was mid-process when the app closed goes back in the queue
    for s in load():
        if s.get("busy") and s.get("photo"):
            PHOTO_Q.put(s["id"])
    threading.Thread(target=photo_worker, daemon=True).start()
    threading.Thread(target=render_worker, daemon=True).start()
    ThreadingHTTPServer.allow_reuse_address = os.name != "nt"  # on Windows reuse lets a second copy share the port silently
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    except OSError:
        print(f"Port {PORT} is already in use: the generator is probably open already at http://localhost:{PORT}")
        if "--no-browser" not in sys.argv:
            webbrowser.open(f"http://localhost:{PORT}")
        return
    url = f"http://localhost:{PORT}"
    print(f"IBW PIP generator running at {url}  (Ctrl+C to stop)")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    srv.serve_forever()


if __name__ == "__main__":
    main()
