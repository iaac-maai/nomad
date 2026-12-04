"""NOMAD local site server (127.0.0.1 only): serves the nomad folder like `python -m http.server`
and saves the facade booklet decisions to 3_facade/library/decisions.json (+ decisions_log.jsonl history).
Run (.venv): python 3_facade/code/library_server.py 8766      (launch.json: nomad-site)
Local only. Never exposed, never published.
"""
import json
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "3_facade/library"
DEC = LIB / "decisions.json"
LOG = LIB / "decisions_log.jsonl"
API = "/api/facade_decisions"
ALLOWED = {"approve", "reject", "correct", "corrected", "review", None}
IMG_API = "/api/facade_image"
GEN_API = "/api/facade_generate"                         # user, 4 Dec: click a building on the 3D map -> its facade is drafted
AUTO = LIB / "auto"
REF_RE = __import__("re").compile(r"^[0-9]{7}[A-Z]{2}[0-9]{4}[A-Z]$")
QUEUE = []
IMG_DIR = "private/facade_corrections_PRIVATE"          # her screenshots: private, never uploaded
IMG_TYPES = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp", "image/gif": "gif"}
LOCK = threading.Lock()
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
ORIGINS = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}


def refs():
    return {b["ref"] for b in json.load(open(LIB / "buildings.json", encoding="utf-8"))["buildings"]}


def read():
    try:
        return json.load(open(DEC, encoding="utf-8"))
    except Exception:
        return {}


def gen_status(ref):
    f = AUTO / f"{ref}.json"
    try:
        return json.load(open(f, encoding="utf-8"))
    except Exception:
        return None


PREFETCH = []                                             # neighbours of a clicked building, drafted while nobody waits
FINISH = []                                               # booklet pages / pictures after a fast draft (CPU, background)
FAST = {"p": None, "lock": threading.Lock()}


def fast_proc():
    with FAST["lock"]:
        return _fast_proc()


def _fast_proc():
    """The fast facade worker (tools/sam3-venv, facade_fast.py serve): SAM 3 + Catastro + Street View index stay loaded."""
    import subprocess
    p = FAST["p"]
    if p and p.poll() is None:
        return p
    p = subprocess.Popen([str(ROOT / "tools/sam3-venv/Scripts/python.exe"), str(ROOT / "3_facade/code/facade_fast.py"), "serve"],
                         cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
    while True:                                           # wait for {"ready": s}
        line = p.stdout.readline()
        if not line:
            raise RuntimeError("fast facade worker did not start")
        if line.startswith("{") and "ready" in line:
            break
    FAST["p"] = p
    return p


def worker():
    """One facade at a time (one GPU), NEWEST CLICK FIRST: the fast path (about 10 s); if it fails, the full library method."""
    import subprocess
    py = str(ROOT / ".venv/Scripts/python.exe")
    while True:
        ref = None
        with LOCK:
            if QUEUE:
                ref = QUEUE.pop()
            elif PREFETCH:
                ref = PREFETCH.pop(0)
                if gen_status(ref):
                    continue
        if not ref:
            time.sleep(0.2); continue
        try:
            p = fast_proc()
            p.stdin.write(ref + chr(10)); p.stdin.flush()
            line = p.stdout.readline()
            while line and not line.startswith("{"):
                line = p.stdout.readline()
            out = json.loads(line) if line else {"ok": False, "msg": "fast worker stopped"}
            if out.get("ok"):
                if not out.get("library"):
                    with LOCK:
                        FINISH.append(ref)
                for f in (ROOT / "3_facade/output/street/by_ref" / f"{ref}.json", ROOT / "3_facade/output/street" / f"{ref[:5]}_street_elevation.json"):
                    try:
                        rows = json.load(open(f, encoding="utf-8"))["buildings"]
                    except Exception:
                        continue
                    if any(r["ref"] == ref for r in rows):
                        with LOCK:
                            PREFETCH.extend(r["ref"] for r in rows if r["ref"] != ref and r["ref"] not in PREFETCH and not gen_status(r["ref"]))
                        break
                continue
            # the fast worker wrote the error into the status: no slow fallback (it would fight SAM 3 for the 6 GB card)
        except Exception as e:
            AUTO.mkdir(parents=True, exist_ok=True)
            (AUTO / f"{ref}.json").write_text(json.dumps({"ref": ref, "state": "error", "msg": str(e)[:300]}), encoding="utf-8")


def finisher():
    import subprocess
    while True:
        ref = None
        with LOCK:
            if FINISH:
                ref = FINISH.pop(0)
        if not ref:
            time.sleep(1); continue
        subprocess.run([str(ROOT / ".venv/Scripts/python.exe"), str(ROOT / "3_facade/code/facade_auto.py"), "finish", ref],
                       cwd=ROOT, capture_output=True, timeout=1800)


def generate(ref):
    st = gen_status(ref)
    if st and st.get("state") in ("queued", "running", "done"):
        return st
    with LOCK:
        if ref not in QUEUE:
            QUEUE.append(ref)
        pos = QUEUE.index(ref) + 1
    AUTO.mkdir(parents=True, exist_ok=True)
    st = {"ref": ref, "state": "queued", "step": f"in the queue ({pos})", "t": time.strftime("%Y-%m-%d %H:%M:%S")}
    (AUTO / f"{ref}.json").write_text(json.dumps(st), encoding="utf-8")
    return st


class H(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Nomad-Facades", "generate")             # the app drafts facades on click only when it sees this
        super().end_headers()

    def _json(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.split("?")[0] == API:
            return self._json(200, read())
        if self.path.split("?")[0] == GEN_API:
            ref = (self.path.split("ref=")[1] if "ref=" in self.path else "")[:14]
            if not REF_RE.match(ref):
                return self._json(400, {"error": "ref"})
            return self._json(200, gen_status(ref) or {"ref": ref, "state": "none"})
        if any(s.startswith(".") for s in self.path.split("?")[0].split("/") if s):
            return self._json(404, {"error": "not found"})          # never serve .env, .git, .venv, .claude
        return super().do_GET()

    def do_POST(self):
        path = self.path.split("?")[0]
        if path not in (API, IMG_API, GEN_API):
            return self._json(404, {"error": "not found"})
        if self.headers.get("Origin") not in ORIGINS | {None}:
            return self._json(403, {"error": "origin"})
        if path == GEN_API:
            try:
                n = int(self.headers.get("Content-Length") or 0)
                ref = str(json.loads(self.rfile.read(min(n, 2000)))["ref"])[:14]
                assert REF_RE.match(ref)
            except Exception:
                return self._json(400, {"error": "bad request"})
            return self._json(200, generate(ref))
        if path == IMG_API:
            return self.image()
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > 20000:
            return self._json(413, {"error": "size"})
        try:
            body = json.loads(self.rfile.read(n))
            ref, d, note = body["ref"], body.get("d"), str(body.get("note") or "")[:4000]
            images = [str(i) for i in (body.get("images") or [])][:30]
            assert ref in refs() and d in ALLOWED
            assert all(i.startswith(f"{IMG_DIR}/{ref}/") and ".." not in i and (ROOT / i).exists() for i in images)
        except Exception:
            return self._json(400, {"error": "bad request"})
        t = time.strftime("%Y-%m-%d %H:%M:%S")
        with LOCK:
            D = read()
            if d is None:
                D.pop(ref, None)
            else:
                prev = D.get(ref) or {}
                D[ref] = {"d": d, "note": note, "images": images, "t": t, "by": body.get("by") or "you"}
                hist = list(prev.get("history") or [])                # every earlier step stays on record
                if prev and prev.get("d") != d:
                    hist.append({k: prev.get(k) for k in ("d", "note", "images", "t", "by", "asked") if prev.get(k) is not None})
                if hist:
                    D[ref]["history"] = hist
                if d == "corrected":                                  # keep what she asked next to what I changed
                    D[ref]["asked"] = (prev.get("asked") if prev.get("d") == "corrected"
                                       else {k: prev.get(k) for k in ("d", "note", "images", "t")})
            tmp = DEC.with_suffix(".tmp")
            tmp.write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, DEC)
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps({"t": t, "ref": ref, "d": d, "note": note, "images": images,
                                    "by": body.get("by") or "you"}, ensure_ascii=False) + "\n")
        return self._json(200, D)

    def image(self):
        ref = self.headers.get("X-Ref", "")
        ext = IMG_TYPES.get((self.headers.get("Content-Type") or "").split(";")[0].strip())
        n = int(self.headers.get("Content-Length") or 0)
        if ref not in refs() or not ext:
            return self._json(400, {"error": "bad request"})
        if n <= 0 or n > 15_000_000:
            return self._json(413, {"error": "size"})
        data = self.rfile.read(n)
        d = ROOT / IMG_DIR / ref
        d.mkdir(parents=True, exist_ok=True)
        name = f"{time.strftime('%Y%m%d_%H%M%S')}_{int(time.time() * 1000) % 1000:03d}.{ext}"
        (d / name).write_bytes(data)
        return self._json(200, {"path": f"{IMG_DIR}/{ref}/{name}"})


if __name__ == "__main__":
    threading.Thread(target=worker, daemon=True).start()
    threading.Thread(target=finisher, daemon=True).start()
    threading.Thread(target=lambda: fast_proc(), daemon=True).start()     # load SAM 3 at start, not at the first click
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), partial(H, directory=str(ROOT)))
    print(f"NOMAD site on http://127.0.0.1:{PORT}  (decisions -> {DEC})", flush=True)
    srv.serve_forever()
