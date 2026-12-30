/* API location for this local frontend. Override with ?api=http://host:port if needed. */
(function () {
  const params = new URLSearchParams(window.location.search);
  const fromQuery = params.get("api");
  const stored = sessionStorage.getItem("marchelink_api");
  if (fromQuery) {
    sessionStorage.setItem("marchelink_api", fromQuery.replace(/\/$/, ""));
  }
  window.MARCHE_LINK = {
    API_BASE: (fromQuery || stored || "http://127.0.0.1:5000").replace(/\/$/, ""),
  };
})();
