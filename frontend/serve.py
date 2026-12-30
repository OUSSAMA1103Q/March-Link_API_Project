#!/usr/bin/env python3
"""Serve the MarchéLink frontend as static files.

The pages call the real API (default http://127.0.0.1:5000). This server
does not store demonstration data and does not replace the backend.
"""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import argparse
import os

# Leaflet comes from the unpkg CDN. Map tiles come from OpenStreetMap.
# The browser calls the local API on localhost.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "script-src 'self' https://unpkg.com; "
    "style-src 'self' 'unsafe-inline' https://unpkg.com; "
    "img-src 'self' data: blob: https://unpkg.com https://*.tile.openstreetmap.org https://tile.openstreetmap.org; "
    "connect-src 'self' http://127.0.0.1:* http://localhost:*; "
    "font-src 'self' data:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


def main():
    parser = argparse.ArgumentParser(description="Serve the MarchéLink frontend")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    root = os.path.dirname(os.path.abspath(__file__))
    os.chdir(root)

    class Handler(SimpleHTTPRequestHandler):
        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            # OpenStreetMap blocks tile requests that send no Referer.
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.send_header("Content-Security-Policy", CONTENT_SECURITY_POLICY)
            super().end_headers()

        def log_message(self, format, *log_args):
            print("[%s] %s" % (self.log_date_time_string(), format % log_args))

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print("MarchéLink frontend: http://%s:%s" % (args.host, args.port))
    print("API expected at http://127.0.0.1:5000")
    server.serve_forever()


if __name__ == "__main__":
    main()
