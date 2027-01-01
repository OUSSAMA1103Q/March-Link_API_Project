(function () {
  const TOKEN_KEY = "marchelink_token";
  const USER_KEY = "marchelink_user";

  function apiBase() {
    return window.MARCHE_LINK.API_BASE;
  }

  function tokenExpired(token) {
    if (!token || typeof token !== "string") return true;
    const parts = token.split(".");
    if (parts.length < 2) return true;
    try {
      const padded = parts[1].replace(/-/g, "+").replace(/_/g, "/");
      const pad = padded.length % 4;
      const json = atob(padded + (pad ? "=".repeat(4 - pad) : ""));
      const payload = JSON.parse(json);
      if (!payload || typeof payload.exp !== "number") return false;
      return payload.exp * 1000 <= Date.now();
    } catch (_err) {
      return true;
    }
  }

  function getToken() {
    const token = localStorage.getItem(TOKEN_KEY);
    if (!token) return null;
    if (tokenExpired(token)) {
      clearSession();
      return null;
    }
    return token;
  }

  function getStoredUser() {
    try {
      return JSON.parse(localStorage.getItem(USER_KEY) || "null");
    } catch (_err) {
      return null;
    }
  }

  function saveSession(token, user) {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }

  function messageFromBody(body, fallback) {
    if (!body || typeof body !== "object") return fallback;
    return body.message || body.msg || body.error || fallback;
  }

  async function request(path, options) {
    const opts = options || {};
    const headers = Object.assign({ Accept: "application/json" }, opts.headers || {});
    if (opts.body !== undefined && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    const token = getToken();
    if (token && opts.auth !== false) {
      headers.Authorization = "Bearer " + token;
    }

    let response;
    try {
      response = await fetch(apiBase() + path, {
        method: opts.method || "GET",
        headers,
        body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
      });
    } catch (_err) {
      const error = new Error(
        "Cannot reach the MarchéLink API at " + apiBase() + ". Start the backend, then refresh."
      );
      error.status = 0;
      throw error;
    }

    let body = null;
    const text = await response.text();
    if (text) {
      try {
        body = JSON.parse(text);
      } catch (_err) {
        body = { message: text };
      }
    }

    // Flask-JWT-Extended returns 401 for a missing/expired token and 422 for a malformed token.
    if ((response.status === 401 || response.status === 422) && opts.auth !== false) {
      clearSession();
      const error = new Error(
        "Your session is invalid or has expired. Please log in again."
      );
      error.status = response.status;
      error.body = body;
      error.authExpired = true;
      throw error;
    }

    if (!response.ok) {
      const error = new Error(messageFromBody(body, "The request could not be completed."));
      error.status = response.status;
      error.body = body;
      throw error;
    }

    return body;
  }

  window.MarcheLinkAPI = {
    getToken,
    getStoredUser,
    saveSession,
    clearSession,
    request,
    health: () => request("/", { auth: false }),
    register: (payload) => request("/api/auth/register", { method: "POST", body: payload, auth: false }),
    login: (payload) => request("/api/auth/login", { method: "POST", body: payload, auth: false }),
    googleStartUrl: () => apiBase() + "/api/auth/google/start",
    googleSession: (ticket) =>
      request("/api/auth/google/session", { method: "POST", body: { ticket }, auth: false }),
    googleComplete: (payload) =>
      request("/api/auth/google/complete", { method: "POST", body: payload, auth: false }),
    googleLink: (payload) =>
      request("/api/auth/google/link", { method: "POST", body: payload, auth: false }),
    me: () => request("/api/auth/me"),
    createRequest: (payload) => request("/api/requests", { method: "POST", body: payload }),
    listMyRequests: () => request("/api/requests"),
    getRequest: (id) => request("/api/requests/" + id),
    cancelRequest: (id) => request("/api/requests/" + id + "/cancel", { method: "POST", body: {} }),
    listAdminRequests: (status) => {
      const query = status ? "?status=" + encodeURIComponent(status) : "";
      return request("/api/admin/requests" + query);
    },
    getAdminRequest: (id) => request("/api/admin/requests/" + id),
    approveRequest: (id, payload) =>
      request("/api/admin/requests/" + id + "/approve", { method: "POST", body: payload || {} }),
    rejectRequest: (id, payload) =>
      request("/api/admin/requests/" + id + "/reject", { method: "POST", body: payload }),
    assignRequest: (id, payload) =>
      request("/api/admin/requests/" + id + "/assign", { method: "POST", body: payload }),
    startRequest: (id) => request("/api/admin/requests/" + id + "/start", { method: "POST", body: {} }),
    completeRequest: (id) =>
      request("/api/admin/requests/" + id + "/complete", { method: "POST", body: {} }),
    listBuildings: () => request("/api/buildings"),
    listAdminBuildings: () => request("/api/admin/buildings"),
    listHabata: () => request("/api/habata"),
    listProducts: () => request("/api/products"),
    listSections: () => request("/api/sections"),
    listAdminSections: () => request("/api/admin/sections"),
    createSection: (payload) => request("/api/admin/sections", { method: "POST", body: payload }),
    updateSection: (id, payload) => request("/api/admin/sections/" + id, { method: "PATCH", body: payload }),
    listAdminUnits: () => request("/api/admin/units"),
    createUnit: (payload) => request("/api/admin/units", { method: "POST", body: payload }),
    listAdminProducts: (query) => request("/api/admin/products" + (query || "")),
    createProduct: (payload) => request("/api/admin/products", { method: "POST", body: payload }),
    updateProduct: (id, payload) => request("/api/admin/products/" + id, { method: "PATCH", body: payload }),
    listStock: (query) => request("/api/admin/stock" + (query || "")),
    adjustStock: (payload) => request("/api/admin/stock/adjust", { method: "POST", body: payload }),
    listMovements: (query) => request("/api/admin/stock/movements" + (query || "")),
    getIntelligence: (query) => request("/api/admin/intelligence" + (query || "")),
    getShortageAlerts: (query) => request("/api/admin/intelligence/alerts" + (query || "")),
    getAdminOverview: () => request("/api/admin/overview"),
    getAdminBoard: (dateValue) => request("/api/admin/board?date=" + encodeURIComponent(dateValue)),
    listAdminHabata: () => request("/api/admin/habata"),
    updateHabata: (id, payload) => request("/api/admin/habata/" + id, { method: "PATCH", body: payload }),
    getRequestWeather: (id) => request("/api/requests/" + id + "/weather"),
    checkHoliday: (dateValue) =>
      request("/api/admin/holidays?date=" + encodeURIComponent(dateValue)),
    listNotifications: () => request("/api/notifications"),
    markNotificationRead: (id) =>
      request("/api/notifications/" + id + "/read", { method: "POST", body: {} }),
  };
})();
