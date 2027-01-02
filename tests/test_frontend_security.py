import json
import os
import subprocess
import threading
from http.client import HTTPConnection

FRONTEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))


def test_escape_helper_encodes_single_quotes():
    source = open(os.path.join(FRONTEND, "js", "html.js"), encoding="utf-8").read()
    assert '.replace(/\'/g, "&#39;")' in source or ".replace(/'/g, \"&#39;\")" in source
    app_source = open(os.path.join(FRONTEND, "js", "app.js"), encoding="utf-8").read()
    assert "window.MarcheLinkHtml.escapeHtml" in app_source


def test_api_override_allows_only_localhost():
    script = r"""
const fs = require("fs");
const vm = require("vm");
const source = fs.readFileSync(process.argv[1], "utf8");

function run(search, stored) {
  const store = {};
  if (stored) store.marchelink_api = stored;
  const context = {
    window: { location: { search, hostname: "127.0.0.1" }, MARCHE_LINK: null },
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


def test_hosted_frontend_uses_configured_api_base():
    script = r"""
const fs = require("fs");
const vm = require("vm");
let source = fs.readFileSync(process.argv[1], "utf8");
source = source.replace(
        'var HOSTED_API_BASE = "https://march-link-api-project.vercel.app";',
        'var HOSTED_API_BASE = "https://api.example.test";',
    )

function run(hostname, search) {
  const store = {};
  const context = {
    window: { location: { search: search || "", hostname }, MARCHE_LINK: null },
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
  return context.window.MARCHE_LINK.API_BASE;
}

const hosted = run("marchelink.pages.dev");
const local = run("127.0.0.1");
const localOverride = run("marchelink.pages.dev", "?api=http://127.0.0.1:5050");
console.log(JSON.stringify({ hosted, local, localOverride }));
"""
    result = subprocess.run(
        ["node", "-e", script, os.path.join(FRONTEND, "js", "config.js")],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(result.stdout)
    assert payload["hosted"] == "https://api.example.test"
    assert payload["local"] == "http://127.0.0.1:5000"
    # Hosted pages still ignore a remote ?api= override. Localhost override stays allowed.
    assert payload["localOverride"] == "http://127.0.0.1:5050"


def test_hosted_frontend_does_not_fall_back_to_localhost():
    script = r"""
const fs = require("fs");
const vm = require("vm");
const source = fs.readFileSync(process.argv[1], "utf8");
const store = {};
const context = {
  window: { location: { search: "", hostname: "marchelink.pages.dev" }, MARCHE_LINK: null },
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
console.log(JSON.stringify({
  base: context.window.MARCHE_LINK.API_BASE,
  hosted: context.window.MARCHE_LINK.hostedApiBase,
}));
"""
    result = subprocess.run(
        ["node", "-e", script, os.path.join(FRONTEND, "js", "config.js")],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(result.stdout)
    assert payload["hosted"] == "https://march-link-api-project.vercel.app"
    assert payload["base"] == "https://march-link-api-project.vercel.app"
    assert "127.0.0.1" not in payload["base"]
    source = open(os.path.join(FRONTEND, "js", "config.js"), encoding="utf-8").read()
    assert "HOSTED_API_BASE" in source
    assert "https://march-link-api-project.vercel.app" in source
    assert "marchelink-api-x5ai.onrender.com" not in source
    headers = open(os.path.join(FRONTEND, "_headers"), encoding="utf-8").read()
    assert "https://march-link-api-project.vercel.app" in headers
    assert "marchelink-api-x5ai.onrender.com" not in headers


def test_map_popup_shows_html_label_as_text():
    script = r"""
const fs = require("fs");
const vm = require("vm");

const htmlSource = fs.readFileSync(process.argv[1], "utf8");
const mapSource = fs.readFileSync(process.argv[2], "utf8");
const popupHtml = [];
const markerHtml = [];

function makeEl() {
  return {
    innerHTML: "",
    id: "market-map",
  };
}

const context = {
  window: {},
  document: {
    getElementById: () => makeEl(),
  },
  setTimeout: (fn) => fn(),
  L: {
    divIcon: (opts) => {
      markerHtml.push(opts.html);
      return opts;
    },
    map: () => ({
      setView() { return this; },
      invalidateSize() {},
    }),
    tileLayer: () => ({ addTo() { return this; } }),
    marker: () => ({
      addTo() { return this; },
      bindPopup(html) { popupHtml.push(html); return this; },
      on() { return this; },
    }),
  },
};
context.window = context;
vm.createContext(context);
vm.runInContext(htmlSource, context);
vm.runInContext(mapSource, context);

const payload = '<img src=x onerror=alert(1)>';
context.MarcheLinkMap.renderMarketMap("market-map", {
  buildings: [{
    id: 1,
    building: payload,
    name: "Name " + payload,
    available: true,
    latitude: 36.75,
    longitude: 10.21,
  }],
});

const popup = popupHtml[0] || "";
const marker = markerHtml[0] || "";
const textOnly = popup
  .replace(/<br\s*\/?>/gi, " ")
  .replace(/<\/?strong>/gi, "")
  .replace(/<\/?em>/gi, "")
  .replace(/&lt;/g, "<")
  .replace(/&gt;/g, ">")
  .replace(/&quot;/g, '"')
  .replace(/&#39;/g, "'")
  .replace(/&amp;/g, "&");

console.log(JSON.stringify({
  popup,
  marker,
  textOnly,
  rawTagInPopup: popup.includes("<img"),
  rawTagInMarker: marker.includes("<img"),
}));
"""
    result = subprocess.run(
        [
            "node",
            "-e",
            script,
            os.path.join(FRONTEND, "js", "html.js"),
            os.path.join(FRONTEND, "js", "map.js"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(result.stdout)
    assert payload["rawTagInPopup"] is False
    assert payload["rawTagInMarker"] is False
    assert "&lt;img src=x onerror=alert(1)&gt;" in payload["popup"]
    assert "<img src=x onerror=alert(1)>" in payload["textOnly"]
    assert "<img" not in payload["popup"]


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
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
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
        assert headers["referrer-policy"] == "strict-origin-when-cross-origin"
        csp = headers["content-security-policy"]
        assert "https://unpkg.com" in csp
        html = open(os.path.join(FRONTEND, "index.html"), encoding="utf-8").read()
        assert "js/vendor/chart.umd.min.js" in html
        assert os.path.exists(os.path.join(FRONTEND, "js", "vendor", "chart.umd.min.js"))
        assert "tiles.maps.eox.at" in csp
        assert "tile.openstreetmap.org" not in csp
        assert "http://127.0.0.1:*" in csp
        assert "http://localhost:*" in csp
    finally:
        server.shutdown()
        server.server_close()
        os.chdir(previous)
