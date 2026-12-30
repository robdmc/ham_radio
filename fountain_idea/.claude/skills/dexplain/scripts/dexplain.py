# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""dexplain: comments on local HTML pages, kept in the project's _dexplain_ folder. See references/contract.md.

  open PAGE                          take a page on, start this project's server if needed, open the page in the browser
  pages                              the pages this project knows, with their comment counts
  list [PAGE or PAGE-ID]             comments, open ones unless --status says otherwise
  show ID                            one comment, with everything the person was looking at
  replay ID [--out FILE]             a picture of what they saw, with the click marked
  reply ID TEXT [--status answered]  answer it
  status ID changed                  mark it
  check PAGE [--shots] [--step NAME] [--scene N] [--at SECONDS] [--state JSON] [--scale N]
                                     load a page in a headless browser: errors, the contract, every step fits the window
  serve [--port N]                   run this project's server here (open does this for you, in the background)
  stop                               stop this project's server

Everything but open, serve and stop works on the files alone, with no server running.
Run from inside the project, or add --project DIR after the command.
"""
import argparse, fcntl, hashlib, hmac, html, json, mimetypes, os, re, secrets, shutil, signal, socket, subprocess, sys, tempfile, textwrap, time, webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, quote, unquote, urlsplit
from urllib.request import urlopen

ME = Path(__file__).resolve()
STORE, API, CLIENT = "_dexplain_", "/__dexplain__/", ME.with_name("client.js")
STATUSES, KINDS = ("open", "answered", "changed", "declined", "resolved"), ("question", "change", "note")
PORT, BIGGEST = 8778, 4_000_000
SKIP = {"node_modules", "__pycache__", "target", STORE}      # folders never searched for pages; hidden ones are skipped too
IGNORE = "# dexplain: only what can be made again stays out of git\nserver.json\nserver.log\n*/replays/\n"
ID_LINE = re.compile(rb"""<meta\s+name=["']dexplain-id["']\s+content=["']([a-z0-9][a-z0-9_-]{0,63})["']\s*/?>""", re.I)


def version_of(data): return hashlib.sha256(data).hexdigest()[:16]
def now(): return datetime.now().astimezone().isoformat(timespec="seconds")
def is_page(path): return path.suffix.lower() in (".html", ".htm")


# ---------- the project: the folder that holds _dexplain_ ----------

def project_above(start):
    for d in (start, *start.parents):
        if (d / STORE).is_dir(): return d


def project_of(a, page=None, create=False):
    """The project a command works in: --project, or the nearest _dexplain_ going up from the page (or from here)."""
    here = Path.cwd().resolve()
    p = Path(a.project).resolve() if a.project else project_above(page.parent if page else here)
    if not p:
        if not create: sys.exit(f"no {STORE} folder here or above. Take a page on first with: open PAGE. Or name the project with --project DIR.")
        p = here if not page or page.is_relative_to(here) else page.parent
    if not (p / STORE).is_dir():
        if not create: sys.exit(f"{p} has no {STORE} folder")
        (p / STORE).mkdir(parents=True); print(f"created   {p / STORE}")
    if (p / STORE).is_symlink(): sys.exit(f"{p / STORE} is a link; dexplain wants a real folder")
    if create and not (p / STORE / ".gitignore").exists(): (p / STORE / ".gitignore").write_text(IGNORE)
    if page and not page.is_relative_to(p): sys.exit(f"{page} is outside the project {p}")
    return p


# ---------- one page: its id line, and its folder _dexplain_/<id>/ ----------

def id_in(path):
    try:
        with open(path, "rb") as f: m = ID_LINE.search(f.read(16384))
    except OSError: return None
    return m.group(1).decode() if m else None


def stamp(path, pid):
    """Writes the id line into a page: after its charset line, or as near the top of the head as it can."""
    data = path.read_bytes(); line = f'<meta name="dexplain-id" content="{pid}">'.encode(); top = data[:16384]
    if ID_LINE.search(top): new = ID_LINE.sub(line, data, 1)
    else:
        m = re.search(rb"<meta[^>]*charset[^>]*>", top, re.I) or re.search(rb"<head[^>]*>", top, re.I) or re.search(rb"<!doctype[^>]*>", top, re.I)
        nl = b"\r\n" if b"\r\n" in top else b"\n"; at = m.end() if m else 0
        new = data[:at] + (nl + line if m else line + nl) + data[at:]
    tmp = path.with_name(f".{path.name}.dexplain"); tmp.write_bytes(new); shutil.copymode(path, tmp); os.replace(tmp, path)      # never a half-written page


def append(folder, event):
    """Adds one event to a page's log. The lock and the single write keep the server and the command line from mixing lines."""
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "log.jsonl", "ab+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        size = f.seek(0, os.SEEK_END); lead = b""
        if size: f.seek(size - 1); lead = b"" if f.read(1) == b"\n" else b"\n"      # someone may have added a line by hand
        f.write(lead + json.dumps(event, ensure_ascii=False).encode() + b"\n")
    return event


def load(folder):
    """A page's log folded up: where the page was last seen, and its comments with their replies, status and history. Oldest first."""
    log, path, found = folder / "log.jsonl", None, {}
    if not log.is_file(): return None, []
    for n, line in enumerate(log.read_bytes().split(b"\n"), 1):
        if not line.strip(): continue
        try:
            e = json.loads(line); kind = e["type"]
            if kind == "page": path = e["path"]
            elif kind == "comment": found[e["id"]] = {**e, "status": "open", "replies": [], "history": []}
            elif kind == "reply": found[e["comment"]]["replies"].append(e)
            elif kind == "status": found[e["comment"]]["status"] = e["status"]; found[e["comment"]]["history"].append(e)
        except (ValueError, KeyError, TypeError) as x: print(f"skipped line {n} of {log}: {x!r}", file=sys.stderr)
    return path, list(found.values())


def known_pages(project):
    """id -> the path each page was last seen at, relative to the project."""
    return {d.name: load(d)[0] for d in sorted((project / STORE).iterdir()) if d.is_dir() and (d / "log.jsonl").is_file()}


def page_event(pid, rel): return {"type": "page", "time": now(), "id": pid, "path": rel}


def fresh_id(project, file):
    name = file.parent.name if file.stem.lower() in ("index", "main", "page", "default") else file.stem
    slug = "-".join(re.findall("[a-z0-9]+", name.lower()))[:30].strip("-") or "page"
    while (project / STORE / (pid := f"{slug}-{secrets.token_hex(2)}")).exists(): pass
    return pid


def resolve(project, file, adopt):
    """Which page a file is: (id, what was found). With adopt, also writes whatever makes the tie hold: the id line, a folder, a new path."""
    rel = file.relative_to(project).as_posix(); known = known_pages(project); pid = id_in(file); store = project / STORE
    if pid and pid in known:
        was = known[pid]
        if was == rel: return pid, "known"
        if was and id_in(project / was) == pid:                 # the page it names is still where it was, so this file is a copy of it
            if not adopt: return None, f"a copy of {was}"
            pid = fresh_id(project, file); stamp(file, pid); append(store / pid, page_event(pid, rel)); return pid, f"a copy of {was}, so it now has its own id"
        if adopt: append(store / pid, page_event(pid, rel))
        return pid, f"moved from {was}"
    if pid:                                                     # an id line this project has no folder for: a fresh clone, or a page from elsewhere
        if adopt: append(store / pid, page_event(pid, rel))
        return pid, "new here, keeping the id it came with"
    lost = next((i for i, p in known.items() if p == rel), None)
    if lost:                                                    # a known page whose id line is gone: something rewrote the file
        if adopt: stamp(file, lost)
        return lost, "known by its path; its id line was missing" + (" and is back" if adopt else "")
    if not adopt: return None, "not taken on yet"
    pid = fresh_id(project, file); stamp(file, pid); append(store / pid, page_event(pid, rel)); return pid, "new"


def locate(project, pid, path):
    """The file a page lives in now. If it is not where the log says, looks through the project for its id line and notes the new place."""
    if path and id_in(project / path) == pid: return project / path
    for at, folders, files in os.walk(project):
        folders[:] = sorted(f for f in folders if f not in SKIP and not f.startswith("."))
        for name in sorted(files):
            f = Path(at) / name
            if is_page(f) and id_in(f) == pid: append(project / STORE / pid, page_event(pid, f.relative_to(project).as_posix())); return f
    return project / path if path and (project / path).is_file() else None      # there, but without its id line


def comments_of(project, pid):
    folder = project / STORE / pid; path, found = load(folder); file = locate(project, pid, path)
    return [{**c, "page_id": pid, "page_file": str(file) if file else None, "folder": str(folder)} for c in found]


def comments(project, what=None):
    """Every comment in the project, or those on one page, named by its id or its file."""
    known = known_pages(project)
    if what is None: return [c for pid in known for c in comments_of(project, pid)]
    if what in known: return comments_of(project, what)
    file = Path(what).resolve()
    if not file.is_file(): sys.exit(f"{what} is neither a page id of this project nor a file. Known ids: {', '.join(known) or 'none'}")
    pid, why = resolve(project, file, adopt=False)
    return comments_of(project, pid) if pid in known else []


def find(project, wanted):
    hits = [c for c in comments(project) if c["id"].startswith(wanted)]
    if len(hits) != 1: sys.exit(f"{len(hits)} comments in {project} have an id starting with {wanted!r}" + (": " + ", ".join(c["id"] for c in hits) if hits else ""))
    return hits[0]


def new_comment_id(project):
    used = {c["id"] for pid in known_pages(project) for c in load(project / STORE / pid)[1]}
    while (i := "c" + secrets.token_hex(3)) in used: pass
    return i


def reply_event(c, author, text): return {"type": "reply", "id": "r" + secrets.token_hex(3), "time": now(), "comment": c["id"], "author": author, "text": text}
def status_event(c, status, by, page): return {"type": "status", "time": now(), "comment": c["id"], "status": status, "by": by, "version": version_of(page.read_bytes()) if page and page.is_file() else None}


# ---------- the server ----------

class Refused(Exception):
    def __init__(self, code, why): super().__init__(why); self.code = code


class Handler(BaseHTTPRequestHandler):
    protocol_version, server_version = "HTTP/1.1", "dexplain"
    root = token = None; port = 0; served = {}         # served: version -> the page's bytes, so a comment can keep the page it was made on
    def log_message(self, *a): pass

    def do_GET(self): self.answer(self.get)
    def do_HEAD(self): self.answer(self.get)
    def do_POST(self): self.answer(self.post)

    def answer(self, work):
        try:
            if self.headers.get("Host") not in (f"127.0.0.1:{self.port}", f"localhost:{self.port}"): raise Refused(403, "wrong host")       # a site whose name was pointed at this machine
            work()
        except Refused as x: self.close_connection = True; self.reply(x.code, {"error": str(x)})
        except (BrokenPipeError, ConnectionResetError): self.close_connection = True
        except Exception as x: print(f"{now()} error on {self.path}: {x!r}", file=sys.stderr, flush=True); self.close_connection = True; self.reply(500, {"error": f"dexplain failed; see {STORE}/server.log"})

    def reply(self, code, body, kind="application/json", **headers):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in {"Content-Type": kind, "Content-Length": len(data), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                     "Cross-Origin-Resource-Policy": "same-origin", "Content-Security-Policy": "frame-ancestors 'self'", **headers}.items(): self.send_header(k.replace("_", "-"), str(v))
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(data)

    def file(self, url_path):
        """The file or folder a URL names. Refuses the store, anything hidden, and anything outside the project, also through a link."""
        closed = lambda parts: any(p.startswith(".") or p == STORE or "\\" in p or "\0" in p for p in parts)
        parts = [p for p in unquote(url_path).split("/") if p]
        if closed(parts): raise Refused(403, "refused path")
        path = self.root.joinpath(*parts).resolve()
        if not path.is_relative_to(self.root) or closed(path.relative_to(self.root).parts): raise Refused(403, "refused path")
        if not path.exists(): raise Refused(404, "no such file")
        return path

    def page(self, url_path):
        path = self.file(str(url_path))
        if path.is_dir(): path /= "index.html"
        if not path.is_file() or not is_page(path): raise Refused(404, "no such page")
        return path

    def check_token(self):
        if not hmac.compare_digest(self.headers.get("X-Dexplain-Token", "").encode(), self.token.encode()): raise Refused(403, "bad token")

    def get(self):
        url = urlsplit(self.path)
        if url.path == API + "client.js": return self.reply(200, CLIENT.read_bytes(), "text/javascript; charset=utf-8")
        if url.path == API + "ping": return self.reply(200, {"dexplain": True, "project": str(self.root)})
        if url.path == API + "poll": return self.poll(parse_qs(url.query))
        if url.path == "/favicon.ico" and not (self.root / "favicon.ico").exists(): return self.reply(204, b"")      # browsers always ask
        path = self.file(url.path)
        if path.is_dir():
            if not url.path.endswith("/"): return self.reply(301, b"", Location=quote("/" + path.relative_to(self.root).as_posix()) + "/")
            if not (path / "index.html").is_file(): return self.reply(200, self.listing(path), "text/html; charset=utf-8")
            path /= "index.html"
        data = path.read_bytes()
        if is_page(path):
            version = version_of(data); self.served[version] = data
            return self.reply(200, with_client(data, f'data-token="{self.token}" data-version="{version}"'), "text/html" if re.search(rb"<meta[^>]+charset", data[:4096], re.I) else "text/html; charset=utf-8")
        self.reply(200, data, mimetypes.guess_type(path.name)[0] or "application/octet-stream")

    def listing(self, path):
        rows = "".join(f'<li><a href="{quote(p.name)}{"/" * p.is_dir()}">{html.escape(p.name)}{"/" * p.is_dir()}</a>' for p in sorted(path.iterdir()) if not p.name.startswith(".") and p.name != STORE and (p.is_dir() or is_page(p)))
        return f'<!DOCTYPE html><meta charset="utf-8"><title>{html.escape(path.name)}</title><body style="font:17px/1.6 system-ui; margin:2em"><h1 style="font-size:22px">Folders and pages in {html.escape(path.name)}</h1><ul>{rows}</ul>'.encode()

    def poll(self, q):
        """What an open page asks every second: has my file changed, and are there new comments, replies or marks?"""
        self.check_token(); page = self.page(q.get("page", [""])[0]); out = {}
        pid, _ = resolve(self.root, page, adopt=False); log = self.root / STORE / pid / "log.jsonl" if pid else None
        s = page.stat(); out["version"] = version_of(page.read_bytes()) if time.time() - s.st_mtime > 0.3 else None      # still being written, perhaps
        t = log.stat() if log and log.is_file() else None; stamp_ = f"{pid}-{t.st_mtime_ns}-{t.st_size}" if t else "none"
        if stamp_ != q.get("stamp", [""])[0]: out |= {"stamp": stamp_, "comments": load(log.parent)[1] if t else []}
        self.reply(200, out)

    def post(self):
        if self.headers.get("Origin") != "http://" + self.headers["Host"]: raise Refused(403, "wrong origin")
        self.check_token()
        if self.path != API + "event": raise Refused(404, "no such address")
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 < size <= BIGGEST: raise Refused(413, "too big, or empty")
        try: e = json.loads(self.rfile.read(size)); kind, page = e["type"], self.page(e["page"])
        except (ValueError, KeyError, TypeError): raise Refused(400, "not an event") from None
        text = str(e.get("text", "")).strip()
        if kind in ("comment", "reply") and not text: raise Refused(400, "no text")
        if kind == "comment":
            version, context = str(e.get("version")), e.get("context")
            if e.get("kind") not in KINDS or not isinstance(context, dict) or not re.fullmatch("[0-9a-f]{16}", version): raise Refused(400, "not a comment")
            pid, _ = resolve(self.root, page, adopt=True); folder = self.root / STORE / pid      # the first comment on a page takes it on
            event = {"type": "comment", "id": new_comment_id(self.root), "time": now(), "page": page.relative_to(self.root).as_posix(), "version": version, "kind": e["kind"], "text": text, "context": context}
            append(folder, event); self.keep(folder, version, page); return self.reply(200, {"id": event["id"]})
        pid, _ = resolve(self.root, page, adopt=False); folder = self.root / STORE / str(pid)
        about = next((c for c in load(folder)[1] if c["id"] == e.get("comment")), None)
        if not about: raise Refused(404, "no such comment")
        if kind == "reply":
            append(folder, reply_event(about, "user", text))
            if about["status"] != "open": append(folder, status_event(about, "open", "user", page))       # they are not satisfied, so it goes back on the agent's list
        elif kind == "status" and e.get("status") in ("open", "resolved"): append(folder, status_event(about, e["status"], "user", page))
        else: raise Refused(400, "not an event")
        self.reply(200, {"ok": True})

    def keep(self, folder, version, page):
        copy = folder / "versions" / f"{version}.html"
        if copy.exists(): return
        data = self.served.get(version) or page.read_bytes()
        if version_of(data) != version: return print(f"{now()} no copy of version {version} of {page}: the page changed while the server was restarted", file=sys.stderr, flush=True)
        copy.parent.mkdir(exist_ok=True); copy.write_bytes(data)


def with_client(data, attributes):
    script = f'<script src="{API}client.js" {attributes}></script>'.encode(); at = data.lower().rfind(b"</body>")
    return data + script if at < 0 else data[:at] + script + data[at:]


def running(project):
    """The port this project's server answers on, or None."""
    try:
        port = json.loads((project / STORE / "server.json").read_text())["port"]
        with urlopen(f"http://127.0.0.1:{port}{API}ping", timeout=1) as r: return port if json.load(r).get("project") == str(project) else None
    except (OSError, ValueError, KeyError): return None


def free_port(first):
    for port in range(first, first + 40):
        with socket.socket() as s:
            try: s.bind(("127.0.0.1", port)); return port
            except OSError: pass
    sys.exit(f"no free port from {first} to {first + 39}; choose one with --port")


def serve(a):
    project = project_of(a, create=True); note = project / STORE / "server.json"
    if (port := running(project)): sys.exit(f"this project's server is already running: http://127.0.0.1:{port}/")
    port = a.port or free_port(PORT)
    Handler.root, Handler.token, Handler.port = project, secrets.token_urlsafe(24), port
    try: server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as x: sys.exit(f"cannot use port {port}: {x.strerror}")
    def leave(*_): raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, leave); server.daemon_threads = True
    note.write_text(json.dumps({"port": port, "pid": os.getpid(), "started": now()}) + "\n")
    print(f"Serving {project}\nOpen http://127.0.0.1:{port}/ and right-click any page to comment. Ctrl+C stops.", flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: print()
    finally: server.server_close(); note.unlink(missing_ok=True)


def stop(a):
    project = project_of(a); note = project / STORE / "server.json"
    if not running(project): note.unlink(missing_ok=True); return print("this project's server is not running")
    os.kill(json.loads(note.read_text())["pid"], signal.SIGTERM)
    for _ in range(30):
        if not running(project): return print("stopped")
        time.sleep(0.1)
    sys.exit("asked it to stop, but it still answers")


def open_page(a):
    page = Path(a.page).resolve()
    if page.is_dir(): page /= "index.html"
    if not page.is_file() or not is_page(page): sys.exit(f"not an HTML file: {page}")
    project = project_of(a, page, create=True); pid, found = resolve(project, page, adopt=True)
    print(f"project   {project}\npage      {page.relative_to(project).as_posix()}   id {pid}   ({found})")
    port = running(project); how = "already running"
    if not port:
        port = a.port or free_port(PORT); how = "started"
        with open(project / STORE / "server.log", "ab") as log:
            subprocess.Popen([sys.executable, str(ME), "serve", "--project", str(project), "--port", str(port)], stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
        for _ in range(50):
            if running(project): break
            time.sleep(0.1)
        else: sys.exit(f"the server did not come up; see {project / STORE / 'server.log'}. You can run it yourself in the background: uv run {ME} serve --project {project}")
    url = f"http://127.0.0.1:{port}/" + quote(page.relative_to(project).as_posix())
    print(f"server    http://127.0.0.1:{port}/   ({how})\nopen      {url}")
    if not a.no_browser: webbrowser.open(url)


# ---------- the command line ----------

def where(c):
    x = c["context"]; el = x.get("element", {})
    label, step = (x.get("describe") or {}).get("label"), x["state"].get("step") if isinstance(x.get("state"), dict) else None
    if label and isinstance(step, str) and (old := re.match(r"step \d+, ", label)) and label.startswith(step, old.end()): label = "step " + label[old.end():]      # steps move, so the number it had then would mislead
    return label or " / ".join(x.get("regions", [])) or f"<{el.get('tag')}> {el.get('text', '')[:70]}".strip()


def short(path): return str(path).removeprefix(os.getcwd() + os.sep) if path else "(the page's file is missing)"


def show_pages(a):
    project = project_of(a); known = known_pages(project)
    for pid, path in known.items():
        found = comments_of(project, pid); file = found[0]["page_file"] if found else locate(project, pid, path); n = sum(c["status"] == "open" for c in found)
        print(f"{pid}   {short(file)}   {n} open of {len(found)}")
    port = running(project); print(f"{len(known)} page{'s' * (len(known) != 1)} in {project / STORE}\nserver    " + (f"http://127.0.0.1:{port}/" if port else "not running"))


def show_list(a):
    found = [c for c in comments(project_of(a), a.what) if a.status == "all" or c["status"] == a.status]
    if a.json: return print(json.dumps(found, ensure_ascii=False, indent=1))
    for c in found:
        print(f"{c['id']}  {c['status']}  {c['kind']}  {c['time'][:16].replace('T', ' ')}  {short(c['page_file'])}\n  at: {where(c)}")
        print(textwrap.indent(c["text"], "  > "))
        for r in c["replies"]: print(textwrap.indent(f"{r['author']}: {r['text']}", "    "))
        print()
    print(f"{len(found)} {'comment' + 's' * (len(found) != 1) if a.status == 'all' else a.status}")


def show(a):
    c = find(project_of(a), a.id)
    if a.json: return print(json.dumps(c, ensure_ascii=False, indent=1))
    x, page = c["context"], c["page_file"] and Path(c["page_file"]); copy = Path(c["folder"]) / "versions" / f"{c['version']}.html"; current = version_of(page.read_bytes()) if page else None
    print(f"{c['id']}  {c['status']}  {c['kind']}  {c['time']}\n\n{textwrap.indent(c['text'], '  > ')}\n")
    for r in c["replies"]: print(f"{r['author']}, {r['time']}:\n{textwrap.indent(r['text'], '  > ')}\n")
    for h in c["history"]: print(f"marked {h['status']} by {h['by']}, {h['time']}, page version {h['version']}")
    print(f"page       {page or '(missing)'}   id {c['page_id']}\nversion    {c['version']}  " + (f"(copy: {copy})" if copy.exists() else "(no copy kept)"))
    if current != c["version"]: print("           the page has changed since; compare: " + (f"diff {copy} {page}" if current else "the page is gone"))
    print(f"where      {where(c)}")
    if x.get("describe"): print(f"region     {x['describe'].get('region')}   (search the page source for this name)\ndata       {json.dumps(x['describe'].get('data'), ensure_ascii=False)}")
    if x.get("regions"): print(f"regions    {' < '.join(x['regions'])}   (data-region, innermost first)")
    print(f"element    {x['selector']}\n           <{x['element']['tag']}> {x['element']['text']}")
    if x.get("selected"): print(f"selected   {x['selected']}")
    print(f"click      {json.dumps(x['click'])}\nviewport   {json.dumps(x['viewport'])}\nscroll     {json.dumps(x['scroll'])}\nurl        {x['url']}")
    for e in x.get("errors", []): print(f"error      the page's own {e}")
    if "state" in x: print(f"state      {json.dumps(x['state'], ensure_ascii=False)}")


def reply(a):
    c = find(project_of(a), a.id); text = (sys.stdin.read() if a.text == "-" else a.text).strip()
    if not text: sys.exit("no text")
    if a.status == "resolved" and a.by != "user": sys.exit("Only the user resolves a comment. If they told you to, add --by user.")
    if a.by == "agent" and isinstance(c["context"].get("state"), dict) and c["context"]["state"].get("step") and (n := re.search(r"\bsteps? \d+", text, re.I)): print(f"note: the reply says {n[0]!r}, which goes stale when steps move; next time write the step's name in braces, {{Its name}}")
    append(Path(c["folder"]), reply_event(c, a.by, text)); print(f"replied to {c['id']}")
    if a.status: set_status(a)


def set_status(a):
    if a.status == "resolved" and a.by != "user": sys.exit("Only the user resolves a comment. If they told you to, add --by user.")
    c = find(project_of(a), a.id); append(Path(c["folder"]), status_event(c, a.status, a.by, c["page_file"] and Path(c["page_file"]))); print(f"{c['id']} is now {a.status}")


def playwright():
    """Only replay and check need a browser, so only they fetch Playwright."""
    try: from playwright.sync_api import sync_playwright
    except ImportError:
        if os.environ.get("DEXPLAIN_BROWSER"): raise
        os.execvpe("uv", ["uv", "run", "--with", "playwright", *sys.argv], {**os.environ, "DEXPLAIN_BROWSER": "1"})
    return sync_playwright


HOME = "http://localhost"


def local_files(project, swap, blocked):
    """Answers a headless browser from the project's files and nothing else. swap: path -> bytes to give instead of the file."""
    def give(route):
        url = urlsplit(route.request.url)
        if f"{url.scheme}://{url.netloc}" != HOME: blocked.append(route.request.url); return route.abort()
        if url.path == API + "client.js": return route.fulfill(body=CLIENT.read_bytes(), content_type="text/javascript; charset=utf-8")
        path = (project / unquote(url.path).lstrip("/")).resolve()
        if path in swap: return route.fulfill(body=swap[path], content_type="text/html; charset=utf-8")
        if not path.is_relative_to(project) or not path.is_file(): return route.fulfill(status=404, body="")
        route.fulfill(body=path.read_bytes(), content_type=mimetypes.guess_type(path.name)[0] or "application/octet-stream")
    return give


def replay(a):
    project = project_of(a); c = find(project, a.id); x = c["context"]; folder = Path(c["folder"]); copy = folder / "versions" / f"{c['version']}.html"
    if not copy.exists(): sys.exit(f"no copy of the page was kept for this comment ({copy})")
    if not c["page_file"]: sys.exit("the page's file is missing, so there is no address to draw it at")
    sync_playwright = playwright(); page = Path(c["page_file"]); blocked, notes = [], []
    out = Path(a.out).resolve() if a.out else folder / "replays" / f"{c['id']}.png"; out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:           # the page as it was, its other files as they are now, and nothing from anywhere else
        browser = p.chromium.launch(channel="chrome"); v = x["viewport"]
        tab = browser.new_context(viewport={"width": v["width"], "height": v["height"]}, device_scale_factor=v["dpr"]).new_page()
        tab.route("**/*", local_files(project, {page: with_client(copy.read_bytes(), 'data-mode="replay"')}, blocked)); tab.on("pageerror", lambda e: notes.append(f"the page had an error: {e}")); tab.clock.install()
        u = urlsplit(x["url"]); tab.goto(HOME + quote("/" + page.relative_to(project).as_posix()) + (f"?{u.query}" if u.query else "") + (f"#{u.fragment}" if u.fragment else ""), wait_until="load")
        if "state" in x:
            try: tab.wait_for_function("!!(window.pageContext && window.pageContext.setState)", timeout=5000)
            except Exception: notes.append("the page never offered setState")
        tab.evaluate("document.fonts.ready.then(() => 0)")
        tab.clock.pause_at(tab.evaluate("Date.now()") / 1000 + 1)       # stop the page's clock, so a moving picture stays at the moment of the click
        wrong = tab.evaluate("c => window.dexplainReplay.restore(c)", x); tab.clock.run_for(40)       # two frames, for the page to draw
        tab.evaluate("([c, label]) => { window.dexplainReplay.mark(c, label); }", [x, c["id"]]); tab.screenshot(path=out, animations="disabled"); browser.close()
    print(out)
    for n in ([wrong] if wrong else []) + notes + ([f"left out, not on this machine: {', '.join(blocked[:5])}"] if blocked else []): print("note:", n, file=sys.stderr)


LOOK = """() => {
  const p = window.pageContext, has = n => typeof p?.[n] === 'function';
  return { id: p?.id ?? null, offers: ['getState', 'setState', 'describe', 'goTo'].filter(has), steps: Array.isArray(p?.steps) ? p.steps.map(String) : null, scenes: has('goToScene') && p.scenes ? p.scenes : {} };
}"""
PROBE = """() => {
  const p = window.pageContext, out = [], doc = document.documentElement, copy = v => JSON.parse(JSON.stringify(v));
  const tall = Math.max(doc.scrollHeight, document.body.scrollHeight), wide = Math.max(doc.scrollWidth, document.body.scrollWidth);
  if (tall > innerHeight + 1) out.push(`the page is ${tall} px tall, ${tall - innerHeight} more than the window, so it scrolls`);
  if (wide > innerWidth + 1) out.push(`the page is ${wide} px wide, ${wide - innerWidth} more than the window`);
  if (typeof p?.getState === 'function') {
    let s;
    try { s = copy(p.getState()); if (s === undefined || s === null || typeof s !== 'object') out.push('getState did not return an object'); } catch (e) { out.push('getState failed: ' + e); }
    if (s && typeof p.setState === 'function') try {
      p.setState(copy(s)); const t = copy(p.getState()), keys = [...new Set([...Object.keys(s), ...Object.keys(t)])].filter(k => JSON.stringify(s[k]) !== JSON.stringify(t[k]));
      if (keys.length) out.push('setState(getState()) did not give the same state back; these differ: ' + keys.join(', '));
    } catch (e) { out.push('setState failed: ' + e); }
  }
  const regions = new Set();
  if (typeof p?.describe === 'function') for (let i = 1; i < 8; i++) for (let j = 1; j < 6; j++) {
    const x = innerWidth * i / 8, y = innerHeight * j / 6;
    try {
      const d = p.describe(x, y); if (d == null) continue; copy(d);
      if (typeof d.region !== 'string' || typeof d.label !== 'string') { out.push(`describe(${x}, ${y}) lacks a region or a label`); i = j = 9; }
      else if ('order' in d && !Number.isFinite(d.order)) { out.push(`describe(${x}, ${y}) gave an order that is not a number`); i = j = 9; }
      else regions.add(d.region);
    } catch (e) { out.push(`describe(${x}, ${y}) failed: ${e}`); i = j = 9; }
  }
  return { problems: out, regions: [...regions] };
}"""


def check(a):
    page = Path(a.page).resolve()
    if page.is_dir(): page /= "index.html"
    if not page.is_file() or not is_page(page): sys.exit(f"not an HTML file: {page}")
    project = Path(a.project).resolve() if a.project else project_above(page.parent) or page.parent
    try: w, h = (int(n) for n in a.size.lower().split("x"))
    except ValueError: sys.exit("--size is WIDTHxHEIGHT, such as 1366x768")
    try: change = json.loads(a.state) if a.state else None
    except ValueError as x: sys.exit(f"--state is a JSON object of state values to change, such as '{{\"count\": 64}}': {x}")
    if change is not None and not isinstance(change, dict): sys.exit("--state is a JSON object")
    sync_playwright = playwright(); blocked, problems = [], []; shots = None
    if a.shots is not None: shots = Path(a.shots).resolve() if a.shots else Path(tempfile.gettempdir()) / "dexplain-shots" / f"{page.parent.name}-{page.stem}"; shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome"); tab = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=a.scale).new_page(); at = ["while loading"]
        tab.route("**/*", local_files(project, {}, blocked)); tab.clock.install()
        tab.on("pageerror", lambda e: problems.append(f"{at[0]}: the page's script failed: {e}")); tab.on("console", lambda m: m.type == "error" and problems.append(f"{at[0]}: console error: {m.text}"))
        tab.goto(HOME + quote("/" + page.relative_to(project).as_posix()), wait_until="load"); tab.evaluate("document.fonts.ready.then(() => 0)"); tab.clock.run_for(500)
        look = tab.evaluate(LOOK); steps = look["steps"] if look["steps"] and "goTo" in look["offers"] else [None]
        level = 2 if "describe" in look["offers"] else 1 if {"getState", "setState"} <= set(look["offers"]) else 0
        print(f"page      {page}\noffers    level {level}" + (f": {', '.join(look['offers'])}" if look["offers"] else ": nothing, which is fine for commenting") + (f"; {len(look['steps'])} steps" if look["steps"] else "") + f"\nwindow    {w} x {h}")
        if look["steps"] and "goTo" not in look["offers"]: problems.append("the page lists steps but offers no goTo(name), so only its first view was checked")
        if look["steps"] and len(set(look["steps"])) < len(look["steps"]): problems.append("two steps have the same name")
        if a.step and a.step not in steps: sys.exit(f"no step named {a.step!r}. The steps: {', '.join(map(str, look['steps'] or []))}")
        views = [(i, name, k, lasts) for i, name in enumerate(steps) if not a.step or name == a.step for k, lasts in (list(enumerate(look["scenes"].get(name) or [])) or [(None, None)]) if a.scene is None or k == a.scene - 1]      # every scene of a step that has them
        if not views: sys.exit(f"no scene {a.scene} there. Scenes: " + (", ".join(f"{n} has {len(q)}" for n, q in look["scenes"].items()) or "none on this page"))
        for i, name, k, lasts in views:
            at[0] = (f"step {i + 1} ({name})" + (f", scene {k + 1}" if k is not None else "")) if name is not None else "the page"
            try:
                if name is not None: tab.evaluate("n => { window.pageContext.goTo(n); }", name)
                if k: tab.evaluate("k => { window.pageContext.goToScene(k); }", k)
                tab.clock.run_for(round(1000 * (a.at if a.at is not None else lasts + .5 if lasts else 1.5)))      # a second and a half, so that anything fading in has arrived; a scene is looked at when it has played out
                if change: tab.evaluate("c => { const p = window.pageContext; p.setState({ ...JSON.parse(JSON.stringify(p.getState())), ...c }); }", change); tab.clock.run_for(700)
                got = tab.evaluate(PROBE)
            except Exception as x: got = {"problems": [f"could not be checked: {x}"], "regions": []}
            problems += [f"{at[0]}: {m}" for m in got["problems"]]
            if name is not None: print(f"  {i + 1:>2}  {name + (f', scene {k + 1}' if k is not None else ''):<24} {'PROBLEM' if got['problems'] else 'ok':<8} {', '.join(got['regions'])}")
            if shots: tab.screenshot(path=shots / f"{i + 1:02d}{'-' + '-'.join(re.findall('[a-z0-9]+', name.lower())) if name else ''}{f'-scene-{k + 1}' if k is not None else ''}.png", animations="disabled")
        browser.close()
    if blocked: problems.append("the page asks for files that are not on this machine: " + ", ".join(sorted(set(blocked))[:5]))
    if shots: print(f"pictures  {shots}")
    print("\n".join(["problems:"] + [f"  - {m}" for m in problems]) if problems else "no problems found")
    sys.exit(1 if problems else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="command", required=True)
    def command(name, run, about):
        s = sub.add_parser(name, help=about); s.set_defaults(run=run); s.add_argument("--project", help="the folder that holds _dexplain_ (default: the nearest one going up)"); return s
    s = command("open", open_page, "take a page on and open it for commenting"); s.add_argument("page"); s.add_argument("--port", type=int); s.add_argument("--no-browser", action="store_true", help="print the address only")
    command("pages", show_pages, "the pages this project knows")
    s = command("list", show_list, "list comments"); s.add_argument("what", nargs="?", help="a page file or a page id; otherwise every page"); s.add_argument("--status", choices=(*STATUSES, "all"), default="open"); s.add_argument("--json", action="store_true")
    for name, run, about in (("show", show, "one comment in full"), ("replay", replay, "a picture of what the person saw"), ("reply", reply, "answer a comment"), ("status", set_status, "mark a comment")):
        s = command(name, run, about); s.add_argument("id", help="the comment's id, or its first letters")
        if name == "show": s.add_argument("--json", action="store_true")
        if name == "replay": s.add_argument("--out", help="where to put the PNG; otherwise in the page's replays folder")
        if name == "reply": s.add_argument("text", help="the reply, or - to read it from standard input"); s.add_argument("--status", choices=STATUSES, help="also mark it")
        if name == "status": s.add_argument("status", choices=STATUSES)
        if name in ("reply", "status"): s.add_argument("--by", choices=("agent", "user"), default="agent")
    s = command("check", check, "check a page in a headless browser"); s.add_argument("page"); s.add_argument("--size", default="1366x768"); s.add_argument("--shots", nargs="?", const="", metavar="DIR", help="also save a picture of each step: in DIR, or in the system's temporary folder")
    s.add_argument("--step", help="check only the step with this name"); s.add_argument("--at", type=float, metavar="SECONDS", help="how long after a step or a scene opens to look at it (default 1.5; a scene, when it has played out)"); s.add_argument("--scene", type=int, metavar="N", help="check only this scene, counting from 1")
    s.add_argument("--state", metavar="JSON", help="state values to change on each step before looking, to see a control in another position"); s.add_argument("--scale", type=float, default=1, help="pictures this many times larger, to read small text (try 2)")
    s = command("serve", serve, "run this project's server in this terminal"); s.add_argument("--port", type=int)
    command("stop", stop, "stop this project's server")
    a = ap.parse_args(); a.run(a)


if __name__ == "__main__": main()
