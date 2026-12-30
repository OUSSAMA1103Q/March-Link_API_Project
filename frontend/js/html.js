/* Shared HTML escape helper for API and catalog text inserted into the page. */
(function () {
  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  window.MarcheLinkHtml = {
    escapeHtml: escapeHtml,
  };
})();
