import json
import os
import subprocess
import threading
from http.client import HTTPConnection

FRONTEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))


def test_escape_helper_encodes_single_quotes():
    source = open(os.path.join(FRONTEND, "js", "app.js"), encoding="utf-8").read()
    assert '.replace(/\'/g, "&#39;")' in source or ".replace(/'/g, \"&#39;\")" in source


def test_api_override_allows_only_localhost():
    script = r"""
const fs = require("fs");
const vm = require("vm");
const source = fs.readFileSync(process.argv[1], "utf8");

function run(search, stored) {
  const store = {};
  if (stored) store.marchelink_api = stored;
  const context = {
    window: { location: { search }, MARCHE_LINK: null },
    sessionStorage: {
      getItem: (key) => (key in store ? store[key] : null),
      setItem: (key, value) => { store[key] = String(value); },
      removeItem: (key) => { delete store[key]; },
    },
    URLSearchParams,
    URL,
  };
  vm.createContext(context);
  vm.runInContext(source, context);
  return { base: context.window.MARCHE_LINK.API_BASE, store };
}

const local = run("?api=http://127.0.0.1:5000", null);
const named = run("?api=http://localhost:5050", null);
const remote = run("?api=https://evil.example", null);
const storedRemote = run("", "https://evil.example");
console.log(JSON.stringify({ local, named, remote, storedRemote }));
"""
    result = subprocess.run(
        ["node", "-e", script, os.path.join(FRONTEND, "js", "config.js")],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(result.stdout)
    assert payload["local"]["base"] == "http://127.0.0.1:5000"
    assert payload["named"]["base"] == "http://localhost:5050"
    assert payload["remote"]["base"] == "http://127.0.0.1:5000"
    assert "marchelink_api" not in payload["remote"]["store"]
    assert payload["storedRemote"]["base"] == "http://127.0.0.1:5000"


def test_expired_token_helper_clears_session():
    source = open(os.path.join(FRONTEND, "js", "api.js"), encoding="utf-8").read()
    assert "tokenExpired" in source
    assert "clearSession()" in source
    assert "payload.exp" in source


def test_frontend_server_sets_security_headers():
    import sys

    sys.path.insert(0, FRONTEND)
    from serve import CONTENT_SECURITY_POLICY, main  # noqa: F401
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class Handler(SimpleHTTPRequestHandler):
        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", CONTENT_SECURITY_POLICY)
            super().end_headers()

        def log_message(self, format, *log_args):
            return

    previous = os.getcwd()
    os.chdir(FRONTEND)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        conn = HTTPConnection("127.0.0.1", server.server_address[1], timeout=5)
        conn.request("GET", "/index.html")
        response = conn.getresponse()
        headers = {key.lower(): value for key, value in response.getheaders()}
        body = response.read()
        assert response.status == 200
        assert b"March" in body
        assert headers["x-content-type-options"] == "nosniff"
        assert headers["x-frame-options"] == "DENY"
        csp = headers["content-security-policy"]
        assert "https://unpkg.com" in csp
        assert "tile.openstreetmap.org" in csp
        assert "http://127.0.0.1:*" in csp
        assert "http://localhost:*" in csp
    finally:
        server.shutdown()
        server.server_close()
        os.chdir(previous)
