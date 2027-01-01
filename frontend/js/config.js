/* API location for the local frontend and the hosted Cloudflare Pages site.
   Override with ?api= only for localhost URLs. */
(function () {
  var PRODUCTION_API_BASE = "https://marchelink-api-x5ai.onrender.com";

  function allowedApiBase(value) {
    if (!value || typeof value !== "string") return null;
    try {
      const url = new URL(value);
      if (url.protocol !== "http:" && url.protocol !== "https:") return null;
      const host = url.hostname.toLowerCase();
      if (host !== "127.0.0.1" && host !== "localhost") return null;
      return url.origin;
    } catch (_err) {
      return null;
    }
  }

  function pageIsLocal() {
    const host = ((window.location && window.location.hostname) || "").toLowerCase();
    return !host || host === "127.0.0.1" || host === "localhost";
  }

  function defaultApiBase() {
    return pageIsLocal() ? "http://127.0.0.1:5000" : PRODUCTION_API_BASE;
  }

  const params = new URLSearchParams(window.location.search);
  const fromQuery = allowedApiBase(params.get("api"));
  const stored = allowedApiBase(sessionStorage.getItem("marchelink_api"));
  if (fromQuery) {
    sessionStorage.setItem("marchelink_api", fromQuery);
  } else if (sessionStorage.getItem("marchelink_api") && !stored) {
    sessionStorage.removeItem("marchelink_api");
  }
  window.MARCHE_LINK = {
    API_BASE: fromQuery || stored || defaultApiBase(),
    allowedApiBase: allowedApiBase,
  };
})();
