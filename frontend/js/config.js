/* API location for local pages and the hosted Cloudflare Pages site.
   HOSTED_API_BASE is the Vercel API origin used by Cloudflare Pages.
   Local pages still default to http://127.0.0.1:5000. Do not put secrets here.
   Override with ?api= only for localhost URLs. */
(function () {
  var HOSTED_API_BASE = "https://march-link-api-project.vercel.app";

  function allowedLocalApiBase(value) {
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

  function allowedHostedApiBase(value) {
    if (!value || typeof value !== "string") return null;
    try {
      const url = new URL(value);
      if (url.protocol !== "https:") return null;
      if (url.username || url.password) return null;
      if (!url.hostname) return null;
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
    if (pageIsLocal()) return "http://127.0.0.1:5000";
    return allowedHostedApiBase(HOSTED_API_BASE) || "";
  }

  const params = new URLSearchParams(window.location.search);
  const fromQuery = allowedLocalApiBase(params.get("api"));
  const stored = allowedLocalApiBase(sessionStorage.getItem("marchelink_api"));
  if (fromQuery) {
    sessionStorage.setItem("marchelink_api", fromQuery);
  } else if (sessionStorage.getItem("marchelink_api") && !stored) {
    sessionStorage.removeItem("marchelink_api");
  }
  window.MARCHE_LINK = {
    API_BASE: fromQuery || stored || defaultApiBase(),
    allowedApiBase: allowedLocalApiBase,
    hostedApiBase: HOSTED_API_BASE,
  };
})();
