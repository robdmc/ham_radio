"""Comments on local HTML pages, kept in plain files beside the page. See CONTRACT.md.

  uv run sidecar/sidecar.py serve [ROOT] [--port N]            serve ROOT; right-click any page to comment
  uv run sidecar/sidecar.py list [PATH] [--status open]        comments under a folder, or on one page
  uv run sidecar/sidecar.py show ID                            one comment, with everything the person was looking at
  uv run sidecar/sidecar.py replay ID [--out FILE]             a picture of what they saw, with the click marked
  uv run sidecar/sidecar.py reply ID TEXT [--status answered]  answer it
  uv run sidecar/sidecar.py status ID changed                  mark it

Everything but serve works on the files alone, with no server running.
"""
import argparse, fcntl, hashlib, hmac, html, json, mimetypes, os, re, secrets, sys, textwrap, time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, quote, unquote, urlsplit

STORE, API, CLIENT = ".comments", "/__sidecar__/", Path(__file__).resolve().with_name("client.js")
STATUSES, KINDS = ("open", "answered", "changed", "declined", "resolved"), ("question", "change", "note")
PORT, BIGGEST = 8778, 4_000_000
SKIP = {"node_modules", "__pycache__"}      # folders never worth searching; hidden ones are skipped too


def version_of(data): return hashlib.sha256(data).hexdigest()[:16]
def now(): return datetime.now().astimezone().isoformat(timespec="seconds")


# ---------- the store: one folder beside the pages ----------

def append(folder, event):
    """Adds one event to folder's log. The lock and the single write keep the server and the command line from mixing lines."""
    store = folder / STORE; store.mkdir(exist_ok=True)
    if not (store / ".gitignore").exists(): (store / ".gitignore").write_text("*\n")
    with open(store / "log.jsonl", "ab+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        size = f.seek(0, os.SEEK_END); lead = b""
        if size: f.seek(size - 1); lead = b"" if f.read(1) == b"\n" else b"\n"      # someone may have added a line by hand
        f.write(lead + json.dumps(event, ensure_ascii=False).encode() + b"\n")
    return event


def read(folder):
    """The log folded into comments: each with its page file, replies, status and history. Oldest first."""
    log, found = folder / STORE / "log.jsonl", {}
    if not log.is_file(): return []
    for n, line in enumerate(log.read_bytes().split(b"\n"), 1):
        if not line.strip(): continue
        try:
            e = json.loads(line); kind = e["type"]
            if kind == "comment": found[e["id"]] = {**e, "status": "open", "replies": [], "history": [], "page_file": str(folder / PurePosixPath(e["page"]["path"]).name)}
            elif kind == "reply": found[e["comment"]]["replies"].append(e)
            elif kind == "status": found[e["comment"]]["status"] = e["status"]; found[e["comment"]]["history"].append(e)
        except (ValueError, KeyError, TypeError) as x: print(f"skipped line {n} of {log}: {x!r}", file=sys.stderr)
    return list(found.values())


def new_id(folder):
    used = {c["id"] for c in read(folder)}
    while (i := "c" + secrets.token_hex(3)) in used: pass
    return i


def under(path):
    """Every comment under a folder, or on one page."""
    path = Path(path).resolve()
    if not path.exists(): sys.exit(f"no such file or folder: {path}")
    if path.is_file(): return [c for c in read(path.parent) if c["page_file"] == str(path)]
    out = []
    for at, folders, _ in os.walk(path):
        if STORE in folders: out += read(Path(at))
        folders[:] = sorted(f for f in folders if f not in SKIP and not f.startswith("."))
    return out


def find(root, wanted):
    hits = [c for c in under(root) if c["id"].startswith(wanted)]
    if len(hits) != 1: sys.exit(f"{len(hits)} comments under {Path(root).resolve()} have an id starting with {wanted!r}" + ("; try --root" if not hits else ": " + ", ".join(c["id"] for c in hits)))
    return hits[0]


# ---------- the server ----------

class Refused(Exception):
    def __init__(self, code, why): super().__init__(why); self.code = code


class Handler(BaseHTTPRequestHandler):
    protocol_version, server_version = "HTTP/1.1", "sidecar"
    root = token = None; port = 0; served = {}         # served: version -> the page's bytes, so a comment can keep the page it was made on
    def log_message(self, *a): pass

    def do_GET(self): self.answer(self.get)
    def do_HEAD(self): self.answer(self.get)
    def do_POST(self): self.answer(self.post)

    def answer(self, work):
        try:
            if self.headers.get("Host") not in self.names(): raise Refused(403, "wrong host")       # a site whose name was pointed at this machine
            work()
        except Refused as x: self.close_connection = True; self.reply(x.code, {"error": str(x)})
        except (BrokenPipeError, ConnectionResetError): self.close_connection = True
        except Exception as x: print(f"error on {self.path}: {x!r}", file=sys.stderr, flush=True); self.close_connection = True; self.reply(500, {"error": "the sidecar failed; see its terminal"})

    def names(self): return (f"127.0.0.1:{self.port}", f"localhost:{self.port}")

    def reply(self, code, body, kind="application/json", **headers):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        for k, v in {"Content-Type": kind, "Content-Length": len(data), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                     "Cross-Origin-Resource-Policy": "same-origin", "Content-Security-Policy": "frame-ancestors 'self'", **headers}.items(): self.send_header(k.replace("_", "-"), str(v))
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(data)

    def file(self, url_path):
        """The file or folder a URL names. Refuses anything hidden or outside the root, also through a link."""
        parts = [p for p in unquote(url_path).split("/") if p]
        if any(p.startswith(".") or "\\" in p or "\0" in p for p in parts): raise Refused(403, "refused path")
        path = self.root.joinpath(*parts).resolve()
        if not path.is_relative_to(self.root): raise Refused(403, "refused path")
        if any(p.startswith(".") for p in path.relative_to(self.root).parts): raise Refused(403, "refused path")
        if not path.exists(): raise Refused(404, "no such file")
        return path

    def page(self, url_path):
        path = self.file(str(url_path))
        if path.is_dir(): path /= "index.html"
        if not path.is_file() or path.suffix.lower() not in (".html", ".htm"): raise Refused(404, "no such page")
        return path

    def check_token(self):
        if not hmac.compare_digest(self.headers.get("X-Sidecar-Token", "").encode(), self.token.encode()): raise Refused(403, "bad token")

    def get(self):
        url = urlsplit(self.path)
        if url.path == API + "client.js": return self.reply(200, CLIENT.read_bytes(), "text/javascript; charset=utf-8")
        if url.path == API + "poll": return self.poll(parse_qs(url.query))
        if url.path == "/favicon.ico" and not (self.root / "favicon.ico").exists(): return self.reply(204, b"")      # browsers always ask
        path = self.file(url.path)
        if path.is_dir():
            if not url.path.endswith("/"): return self.reply(301, b"", Location=quote("/" + path.relative_to(self.root).as_posix()) + "/")
            if not (path / "index.html").is_file(): return self.reply(200, self.listing(path), "text/html; charset=utf-8")
            path /= "index.html"
        data = path.read_bytes()
        if path.suffix.lower() in (".html", ".htm"): return self.reply(200, self.inject(data), "text/html" if re.search(rb"<meta[^>]+charset", data[:4096], re.I) else "text/html; charset=utf-8")
        self.reply(200, data, mimetypes.guess_type(path.name)[0] or "application/octet-stream")

    def inject(self, data):
        version = version_of(data); self.served[version] = data
        return with_client(data, f'data-token="{self.token}" data-version="{version}"')

    def listing(self, path):
        rows = "".join(f'<li><a href="{quote(p.name)}{"/" * p.is_dir()}">{html.escape(p.name)}{"/" * p.is_dir()}</a>' for p in sorted(path.iterdir()) if not p.name.startswith(".") and (p.is_dir() or p.suffix.lower() in (".html", ".htm")))
        return f'<!DOCTYPE html><meta charset="utf-8"><title>{html.escape(path.name)}</title><body style="font:17px/1.6 system-ui; margin:2em"><h1 style="font-size:22px">Folders and pages in {html.escape(path.name)}</h1><ul>{rows}</ul>'.encode()

    def poll(self, q):
        """What an open page asks every second: has my file changed, and are there new comments, replies or marks?"""
        self.check_token(); page = self.page(q.get("page", [""])[0]); log, out = page.parent / STORE / "log.jsonl", {}
        s = page.stat(); out["version"] = version_of(page.read_bytes()) if time.time() - s.st_mtime > 0.3 else None      # still being written, perhaps
        t = log.stat() if log.is_file() else None; stamp = f"{t.st_mtime_ns}-{t.st_size}" if t else "none"
        if stamp != q.get("stamp", [""])[0]: out |= {"stamp": stamp, "comments": [c for c in read(page.parent) if c["page_file"] == str(page)]}
        self.reply(200, out)

    def post(self):
        if self.headers.get("Origin") != "http://" + self.headers["Host"]: raise Refused(403, "wrong origin")
        self.check_token()
        if self.path != API + "event": raise Refused(404, "no such address")
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 < size <= BIGGEST: raise Refused(413, "too big, or empty")
        try: e = json.loads(self.rfile.read(size)); kind, page = e["type"], self.page(e["page"])
        except (ValueError, KeyError, TypeError): raise Refused(400, "not an event") from None
        folder = page.parent
        if not (folder / STORE).resolve().is_relative_to(self.root) or (folder / STORE).is_symlink(): raise Refused(403, "refused path")
        text = str(e.get("text", "")).strip()
        if kind in ("comment", "reply") and not text: raise Refused(400, "no text")
        if kind == "comment":
            version, context = str(e.get("version")), e.get("context")
            if e.get("kind") not in KINDS or not isinstance(context, dict) or not re.fullmatch("[0-9a-f]{16}", version): raise Refused(400, "not a comment")
            event = {"type": "comment", "id": new_id(folder), "time": now(), "page": {"path": page.relative_to(self.root).as_posix(), "file": str(page)}, "version": version, "kind": e["kind"], "text": text, "context": context}
            append(folder, event); self.keep(folder, version, page); return self.reply(200, {"id": event["id"]})
        about = next((c for c in read(folder) if c["id"] == e.get("comment") and c["page_file"] == str(page)), None)
        if not about: raise Refused(404, "no such comment")
        if kind == "reply":
            append(folder, reply_event(about, "user", text))
            if about["status"] != "open": append(folder, status_event(about, "open", "user"))       # they are not satisfied, so it goes back on the agent's list
        elif kind == "status" and e.get("status") in ("open", "resolved"): append(folder, status_event(about, e["status"], "user"))
        else: raise Refused(400, "not an event")
        self.reply(200, {"ok": True})

    def keep(self, folder, version, page):
        copy = folder / STORE / "versions" / f"{version}.html"
        if copy.exists(): return
        data = self.served.get(version) or page.read_bytes()
        if version_of(data) != version: return print(f"no copy of version {version} of {page}: the page changed while the sidecar was restarted", file=sys.stderr, flush=True)
        copy.parent.mkdir(exist_ok=True); copy.write_bytes(data)


def with_client(data, attributes):
    script = f'<script src="{API}client.js" {attributes}></script>'.encode(); at = data.lower().rfind(b"</body>")
    return data + script if at < 0 else data[:at] + script + data[at:]


def reply_event(c, author, text): return {"type": "reply", "id": "r" + secrets.token_hex(3), "time": now(), "comment": c["id"], "author": author, "text": text}
def status_event(c, status, by):
    page = Path(c["page_file"]); return {"type": "status", "time": now(), "comment": c["id"], "status": status, "by": by, "version": version_of(page.read_bytes()) if page.is_file() else None}


def serve(a):
    root = Path(a.root).resolve()
    if not root.is_dir(): sys.exit(f"not a folder: {root}")
    Handler.root, Handler.token, Handler.port = root, secrets.token_urlsafe(24), a.port
    try: server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    except OSError as x: sys.exit(f"cannot use port {a.port}: {x.strerror}. Is a sidecar already running? Otherwise choose another with --port.")
    server.daemon_threads = True; print(f"Serving {root}\nOpen http://127.0.0.1:{a.port}/ and right-click any page to comment. Ctrl+C stops.", flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: print()
    finally: server.server_close()


# ---------- the command line ----------

def where(c):
    x = c["context"]; el = x.get("element", {})
    return (x.get("describe") or {}).get("label") or " / ".join(x.get("regions", [])) or f"<{el.get('tag')}> {el.get('text', '')[:70]}".strip()


def show_list(a):
    found = [c for c in under(a.path) if a.status == "all" or c["status"] == a.status]
    if a.json: return print(json.dumps(found, ensure_ascii=False, indent=1))
    for c in found:
        print(f"{c['id']}  {c['status']}  {c['kind']}  {c['time'][:16].replace('T', ' ')}  {c['page_file'].removeprefix(os.getcwd() + os.sep)}\n  at: {where(c)}")
        print(textwrap.indent(c["text"], "  > "))
        for r in c["replies"]: print(textwrap.indent(f"{r['author']}: {r['text']}", "    "))
        print()
    print(f"{len(found)} {'comments' if a.status == 'all' else a.status}")


def show(a):
    c = find(a.root, a.id)
    if a.json: return print(json.dumps(c, ensure_ascii=False, indent=1))
    x, page = c["context"], Path(c["page_file"]); copy = page.parent / STORE / "versions" / f"{c['version']}.html"; current = version_of(page.read_bytes()) if page.is_file() else None
    print(f"{c['id']}  {c['status']}  {c['kind']}  {c['time']}\n\n{textwrap.indent(c['text'], '  > ')}\n")
    for r in c["replies"]: print(f"{r['author']}, {r['time']}:\n{textwrap.indent(r['text'], '  > ')}\n")
    for h in c["history"]: print(f"marked {h['status']} by {h['by']}, {h['time']}, page version {h['version']}")
    print(f"page       {page}\nversion    {c['version']}  " + (f"(copy: {copy})" if copy.exists() else "(no copy kept)"))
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
    c = find(a.root, a.id); text = (sys.stdin.read() if a.text == "-" else a.text).strip()
    if not text: sys.exit("no text")
    append(Path(c["page_file"]).parent, reply_event(c, a.by, text)); print(f"replied to {c['id']}")
    if a.status: set_status(a)


def set_status(a):
    if a.status == "resolved" and a.by != "user": sys.exit("Only the user resolves a comment. If they told you to, add --by user.")
    c = find(a.root, a.id); append(Path(c["page_file"]).parent, status_event(c, a.status, a.by)); print(f"{c['id']} is now {a.status}")


def replay(a):
    c = find(a.root, a.id); x, page = c["context"], Path(c["page_file"]); store = page.parent / STORE; copy = store / "versions" / f"{c['version']}.html"
    if not copy.exists(): sys.exit(f"no copy of the page was kept for this comment ({copy})")
    try: from playwright.sync_api import sync_playwright
    except ImportError:              # only this command needs it, so only this command fetches it
        if os.environ.get("SIDECAR_REPLAY"): raise
        os.execvpe("uv", ["uv", "run", "--with", "playwright", *sys.argv], {**os.environ, "SIDECAR_REPLAY": "1"})
    address = PurePosixPath(c["page"]["path"]); root = page.parents[len(address.parts) - 1]; home = "http://localhost"; blocked, notes = [], []

    def give(route):                 # the page as it was, its other files as they are now, and nothing from anywhere else
        url = urlsplit(route.request.url)
        if f"{url.scheme}://{url.netloc}" != home: blocked.append(route.request.url); return route.abort()
        if url.path == API + "client.js": return route.fulfill(body=CLIENT.read_bytes(), content_type="text/javascript; charset=utf-8")
        path = (root / unquote(url.path).lstrip("/")).resolve()
        if path == page: return route.fulfill(body=with_client(copy.read_bytes(), 'data-mode="replay"'), content_type="text/html; charset=utf-8")
        if not path.is_relative_to(root) or not path.is_file(): return route.fulfill(status=404, body="")
        route.fulfill(body=path.read_bytes(), content_type=mimetypes.guess_type(path.name)[0] or "application/octet-stream")

    out = Path(a.out).resolve() if a.out else store / "replays" / f"{c['id']}.png"; out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome"); v = x["viewport"]
        tab = browser.new_context(viewport={"width": v["width"], "height": v["height"]}, device_scale_factor=v["dpr"]).new_page()
        tab.route("**/*", give); tab.on("pageerror", lambda e: notes.append(f"the page had an error: {e}")); tab.clock.install()
        u = urlsplit(x["url"]); tab.goto(home + quote("/" + address.as_posix()) + (f"?{u.query}" if u.query else "") + (f"#{u.fragment}" if u.fragment else ""), wait_until="load")
        if "state" in x:
            try: tab.wait_for_function("!!(window.pageContext && window.pageContext.setState)", timeout=5000)
            except Exception: notes.append("the page never offered setState")
        tab.evaluate("document.fonts.ready.then(() => 0)")
        tab.clock.pause_at(tab.evaluate("Date.now()") / 1000 + 1)       # stop the page's clock, so a moving picture stays at the moment of the click
        wrong = tab.evaluate("c => window.sidecarReplay.restore(c)", x); tab.clock.run_for(40)       # two frames, for the page to draw
        tab.evaluate("([c, label]) => { window.sidecarReplay.mark(c, label); }", [x, c["id"]]); tab.screenshot(path=out, animations="disabled"); browser.close()
    print(out)
    for n in ([wrong] if wrong else []) + notes + ([f"left out, not on this machine: {', '.join(blocked[:5])}"] if blocked else []): print("note:", n, file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("serve", help="serve a folder of pages"); s.add_argument("root", nargs="?", default="."); s.add_argument("--port", type=int, default=PORT); s.set_defaults(run=serve)
    s = sub.add_parser("list", help="list comments"); s.add_argument("path", nargs="?", default=".", help="a folder, or one page"); s.add_argument("--status", choices=(*STATUSES, "all"), default="open"); s.add_argument("--json", action="store_true"); s.set_defaults(run=show_list)
    for name, run, about in (("show", show, "one comment in full"), ("replay", replay, "a picture of what the person saw"), ("reply", reply, "answer a comment"), ("status", set_status, "mark a comment")):
        s = sub.add_parser(name, help=about); s.add_argument("id", help="the comment's id, or its first letters"); s.set_defaults(run=run)
        if name == "show": s.add_argument("--json", action="store_true")
        if name == "replay": s.add_argument("--out", help="where to put the PNG; otherwise in .comments/replays/")
        if name == "reply": s.add_argument("text", help="the reply, or - to read it from standard input"); s.add_argument("--status", choices=STATUSES, help="also mark it")
        if name == "status": s.add_argument("status", choices=STATUSES)
        if name in ("reply", "status"): s.add_argument("--by", choices=("agent", "user"), default="agent")
        s.add_argument("--root", default=".", help="folder to look under (default: here)")
    a = ap.parse_args(); a.run(a)


if __name__ == "__main__": main()
