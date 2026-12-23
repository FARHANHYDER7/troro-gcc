#!/usr/bin/env python3
"""Static preview server with HTTP Range support.

python3 -m http.server ignores Range headers, so browsers can't seek in videos:
the hero's scroll/cursor scrub freezes on frame 1 locally even though it works on
Netlify. This serves byte ranges (206) like Netlify does.

usage: python3 tools/serve.py            # serves ../site on port 3000
       python3 tools/serve.py 8080 somedir
"""
import os
import re
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class RangeHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        rng = self.headers.get("Range")
        path = self.translate_path(self.path)
        if not rng or not os.path.isfile(path):
            return super().send_head()
        m = re.match(r"bytes=(\d*)-(\d*)$", rng.strip())
        size = os.path.getsize(path)
        if not m or (not m.group(1) and not m.group(2)):
            return super().send_head()
        if m.group(1):
            start = int(m.group(1))
            end = int(m.group(2)) if m.group(2) else size - 1
        else:                                   # suffix range: last N bytes
            start, end = max(0, size - int(m.group(2))), size - 1
        end = min(end, size - 1)
        if start > end or start >= size:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.end_headers()
            return None
        f = open(path, "rb")
        f.seek(start)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self._remaining = end - start + 1
        return f

    def copyfile(self, source, outputfile):
        remaining = getattr(self, "_remaining", None)
        if remaining is None:
            return super().copyfile(source, outputfile)
        try:
            while remaining > 0:
                chunk = source.read(min(65536, remaining))
                if not chunk:
                    break
                outputfile.write(chunk)
                remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass            # the browser cancels ranges it no longer needs
        finally:
            self._remaining = None

    def end_headers(self):
        if not self.headers.get("Range"):
            self.send_header("Accept-Ranges", "bytes")
            # preview only: never let the browser reuse a stale page (it showed a
            # morning copy of index.html at "/" after the files had changed)
            self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    # defaults: port 3000, serving the repo's site/ folder
    _site = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    root = sys.argv[2] if len(sys.argv) > 2 else _site
    print(f"serving {root} on http://localhost:{port}  (ctrl-c to stop)")
    ThreadingHTTPServer(("", port), partial(RangeHandler, directory=root)).serve_forever()
