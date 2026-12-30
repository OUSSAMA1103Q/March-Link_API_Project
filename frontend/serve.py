#!/usr/bin/env python3
"""Serve the MarchéLink frontend as static files.

The pages call the real API (default http://127.0.0.1:5000). This server
does not store demonstration data and does not replace the backend.
"""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import argparse
import os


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
            super().end_headers()

        def log_message(self, format, *log_args):
            print("[%s] %s" % (self.log_date_time_string(), format % log_args))

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print("MarchéLink frontend: http://%s:%s" % (args.host, args.port))
    print("API expected at http://127.0.0.1:5000")
    server.serve_forever()


if __name__ == "__main__":
    main()
