"""Serve the website locally, rebuild it when a source file changes and reload the browser.

Usage: npm run dev (or python3 studio/dev.py). Set PORT to use something other than 8000.
"""

import os
import signal
import subprocess
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "output/site"
WATCH = (ROOT / "studio", ROOT / "static")

# Added to pages as they're served, never to the files in output/.
RELOAD = b"""<script>
{
  let version;
  new EventSource("/__reload").onmessage = event => {
    if (version && version !== event.data) location.reload();
    version = event.data;
  };
}
</script>
"""


class Builds:
    """The current build number, and a way to wait for the next one."""

    def __init__(self):
        self.changed = threading.Condition()
        self.version = time.time_ns()

    def bump(self):
        with self.changed:
            self.version = time.time_ns()
            self.changed.notify_all()

    def wait(self, seen, timeout):
        with self.changed:
            self.changed.wait_for(lambda: self.version != seen, timeout)
            return self.version


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, builds, **kwargs):
        self.builds = builds
        super().__init__(*args, **kwargs)

    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path == "/__reload":
            return self.stream_reloads()
        path = Path(self.translate_path(self.path))
        if path.is_dir():
            if not self.path.partition("?")[0].endswith("/"):
                return super().do_GET()  # Redirects to the address with a slash, as Vercel does.
            path /= "index.html"
        if not path.is_file():
            return self.send_page(SITE / "404.html", 404)
        if path.suffix == ".html":
            return self.send_page(path, 200)
        return super().do_GET()

    def send_page(self, path, status):
        body = path.read_bytes().replace(b"</body>", RELOAD + b"</body>")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def stream_reloads(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        version = None
        try:
            while True:
                latest = self.builds.wait(version, 15)
                self.wfile.write(b": still here\n\n" if latest == version else f"data: {latest}\n\n".encode())
                self.wfile.flush()
                version = latest
        except OSError:
            pass  # The page was closed.


def build():
    # A new process picks up edits to the Python files too.
    command = [sys.executable, str(ROOT / "studio/print.py"), "--web"]
    return subprocess.run(command, cwd=ROOT).returncode == 0


def snapshot():
    files = {}
    for folder in WATCH:
        for path in folder.rglob("*"):
            if "__pycache__" in path.parts or path.name.startswith("."):
                continue
            try:
                files[path] = path.stat().st_mtime_ns
            except FileNotFoundError:
                pass  # Deleted while we looked.
    return files


def watch(builds, before):
    while True:
        time.sleep(0.3)
        after = snapshot()
        if after == before:
            continue
        changed = sorted(str(p.relative_to(ROOT)) for p in before.keys() | after.keys() if before.get(p) != after.get(p))
        before = after
        print(f"Changed: {', '.join(changed[:3])}{' and more' if len(changed) > 3 else ''}", flush=True)
        if build():
            builds.bump()
        else:
            print("The build failed, so the last good version is still up.", flush=True)


def main():
    port = int(os.environ.get("PORT", 8000))
    before = snapshot()
    if not build():
        sys.exit(1)
    builds = Builds()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, builds=builds, directory=str(SITE)))
    except OSError as exc:
        sys.exit(f"Can't use port {port}: {exc.strerror}. Try PORT=8001 npm run dev.")
    threading.Thread(target=watch, args=(builds, before), daemon=True).start()
    print(f"hues.la is at http://localhost:{port}/ (Ctrl-C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        signal.signal(signal.SIGINT, signal.SIG_IGN)  # npm passes Ctrl-C on a second time.
        print()


if __name__ == "__main__":
    main()
