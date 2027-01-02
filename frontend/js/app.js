(function () {
  const API = window.MarcheLinkAPI;
  const appMain = document.getElementById("main");
  const header = document.getElementById("site-header");
  const nav = document.getElementById("site-nav");
  const headerUser = document.getElementById("header-user");
  const banner = document.getElementById("assumption-banner");
  const toastRegion = document.getElementById("toast-region");
  const modalRoot = document.getElementById("modal-root");
  const navToggle = document.getElementById("nav-toggle");

  const TIME_SLOTS = [
    "06:00-08:00",
    "08:00-10:00",
    "10:00-12:00",
    "12:00-14:00",
    "14:00-16:00",
  ];
  const STATUSES = [
    "submitted",
    "approved",
    "scheduled",
    "in_progress",
    "completed",
    "rejected",
    "cancelled",
  ];
  const STATUS_LABELS = {
    submitted: "Waiting for review",
    under_review: "Under review",
    approved: "Approved",
    scheduled: "Scheduled",
    in_progress: "In progress",
    completed: "Completed",
    rejected: "Rejected",
    cancelled: "Cancelled",
  };

  const state = {
    user: API.getStoredUser(),
    unread: 0,
    flash: null,
  };

  function escapeHtml(value) {
    return window.MarcheLinkHtml.escapeHtml(value);
  }

  function statusLabel(status) {
    return STATUS_LABELS[status] || status || "Unknown";
  }

  function statusBadge(status) {
    return `<span class="status status-${escapeHtml(status)}">${escapeHtml(statusLabel(status))}</span>`;
  }

  function formatWhen(value) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return escapeHtml(value);
    return date.toLocaleString("en-GB", { timeZone: "Africa/Tunis" }) + " (Tunis)";
  }

  function dash(value) {
    return value == null || value === "" ? "—" : escapeHtml(value);
  }

  function todayISO() {
    const now = new Date();
    const tunis = new Date(now.toLocaleString("en-US", { timeZone: "Africa/Tunis" }));
    const y = tunis.getFullYear();
    const m = String(tunis.getMonth() + 1).padStart(2, "0");
    const d = String(tunis.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
  }

  function toast(message, kind) {
    const el = document.createElement("div");
    el.className = "toast" + (kind === "error" ? " error" : "");
    el.textContent = message;
    toastRegion.appendChild(el);
    setTimeout(() => el.remove(), 4200);
  }

  function setFlash(kind, message) {
    state.flash = { kind, message };
  }

  function takeFlash() {
    const flash = state.flash;
    state.flash = null;
    if (!flash) return "";
    return `<div class="alert ${escapeHtml(flash.kind)}" role="status">${escapeHtml(flash.message)}</div>`;
  }

  function closeModal() {
    modalRoot.hidden = true;
    modalRoot.innerHTML = "";
  }

  function openModal(html) {
    modalRoot.hidden = false;
    modalRoot.innerHTML = `<div class="modal" role="dialog" aria-modal="true">${html}</div>`;
    const first = modalRoot.querySelector("input, textarea, button");
    if (first) first.focus();
  }

  function parseHash() {
    const raw = (location.hash || "#/").replace(/^#/, "");
    const [pathPart, queryPart] = raw.split("?");
    const path = pathPart || "/";
    const query = new URLSearchParams(queryPart || "");
    return { path, query };
  }

  function go(path) {
    location.hash = path.startsWith("#") ? path : "#" + path;
  }

  function isAdmin() {
    return state.user && state.user.role === "admin";
  }

  const chartRegistry = [];

  function destroyCharts() {
    while (chartRegistry.length) {
      const chart = chartRegistry.pop();
      try { chart.destroy(); } catch (_err) { /* already gone */ }
    }
  }

  function renderChart(canvasId, config) {
    if (!window.Chart) return;
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    chartRegistry.push(new window.Chart(canvas, config));
  }

  function queryFromForm(fields) {
    const params = new URLSearchParams();
    fields.forEach(([key, id]) => {
      const el = document.getElementById(id);
      if (el && el.value) params.set(key, el.value);
    });
    const text = params.toString();
    return text ? "?" + text : "";
  }

  function homeFor(user) {
    return user && user.role === "admin" ? "/admin" : "/dashboard";
  }

  function handleAuthError(err) {
    if (err && err.authExpired) {
      state.user = null;
      state.unread = 0;
      setFlash("error", err.message);
      go("/login");
      return true;
    }
    return false;
  }

  async function refreshUnread() {
    if (!state.user) {
      state.unread = 0;
      return;
    }
    try {
      const data = await API.listNotifications();
      state.unread = (data.notifications || []).filter((n) => !n.is_read).length;
    } catch (err) {
      if (!handleAuthError(err)) state.unread = 0;
    }
  }

  function renderChrome() {
    const loggedIn = Boolean(state.user && API.getToken());
    header.hidden = !loggedIn;
    banner.hidden = !loggedIn;
    if (!loggedIn) {
      nav.innerHTML = "";
      headerUser.innerHTML = "";
      return;
    }

    const links = isAdmin()
      ? [
          ["/admin", "Overview"],
          ["/admin/requests", "All requests"],
          ["/admin/board", "Daily board"],
          ["/admin/stock", "Stock"],
          ["/admin/intelligence", "Intelligence"],
          ["/admin/catalogue", "Catalogue"],
          ["/admin/resources", "Buildings"],
          ["/map", "Map"],
          ["/notifications", "Notifications"],
        ]
      : [
          ["/dashboard", "Dashboard"],
          ["/requests/new", "New request"],
          ["/requests", "My requests"],
          ["/map", "Map"],
          ["/notifications", "Notifications"],
        ];

    const current = parseHash().path;
    nav.innerHTML = links
      .map(([href, label]) => {
        const active =
          current === href || (href !== "/admin" && href !== "/dashboard" && current.startsWith(href));
        const extra =
          href === "/notifications" && state.unread
            ? ` <span class="badge">${state.unread}</span>`
            : "";
        return `<a href="#${href}" ${active ? 'aria-current="page"' : ""}>${label}${extra}</a>`;
      })
      .join("");

    headerUser.innerHTML = `
      <div class="user-chip">
        <strong>${escapeHtml(state.user.full_name)}</strong>
        <span>${escapeHtml(state.user.role)}</span>
      </div>
      <button type="button" class="btn secondary" id="logout-btn">Log out</button>
    `;
    document.getElementById("logout-btn").onclick = () => {
      API.clearSession();
      state.user = null;
      setFlash("success", "You have been logged out.");
      go("/login");
    };
  }

  function loadingView(text) {
    appMain.innerHTML = `<div class="loading-panel"><p class="loading">${escapeHtml(text || "Loading…")}</p></div>`;
  }

  function errorView(message) {
    appMain.innerHTML = `<div class="error-panel"><div class="alert error">${escapeHtml(message)}</div></div>`;
  }

  function fieldError(id, message) {
    const input = document.getElementById(id);
    const slot = document.querySelector(`[data-error-for="${id}"]`);
    if (input) input.classList.toggle("invalid", Boolean(message));
    if (slot) slot.textContent = message || "";
  }

  function requireValue(id, label) {
    const input = document.getElementById(id);
    const value = (input && input.value ? input.value : "").trim();
    if (!value) {
      fieldError(id, label + " is required.");
      return null;
    }
    fieldError(id, "");
    return value;
  }

  function renderAuth(mode) {
    header.hidden = true;
    banner.hidden = true;
    const isRegister = mode === "register";
    appMain.innerHTML = `
      <div class="auth-brand">
        <span class="brand-mark" aria-hidden="true">ML</span>
        <div>
          <strong>MarchéLink</strong>
          <div class="muted">Bir El Kassaa wholesale market logistics</div>
        </div>
      </div>
      <div class="auth-shell">
        <section class="auth-hero">
          <h1>Coordinate market arrivals without the guesswork.</h1>
          <p>MarchéLink is a logistics desk for Bir El Kassaa. Buyers and sellers send a bring or collect request. Market staff review it, then assign a day, time, place, and handling team.</p>
          <ul>
            <li>Create an account as a buyer or a seller</li>
            <li>Follow each request from review to completion</li>
            <li>Read in-app notices when the status changes</li>
          </ul>
        </section>
        <section class="auth-card">
          ${takeFlash()}
          <div class="auth-tabs" role="tablist">
            <button type="button" role="tab" id="tab-login" aria-selected="${!isRegister}">Log in</button>
            <button type="button" role="tab" id="tab-register" aria-selected="${isRegister}">Register</button>
          </div>
          <div id="auth-alert"></div>
          ${
            isRegister
              ? `
            <form id="register-form" novalidate>
              <div class="form-grid">
                <div class="full">
                  <label for="full_name">Full name</label>
                  <input id="full_name" name="full_name" autocomplete="name" />
                  <div class="field-error" data-error-for="full_name"></div>
                </div>
                <div class="full">
                  <label for="reg_email">Email</label>
                  <input id="reg_email" name="email" type="email" autocomplete="email" />
                  <div class="field-error" data-error-for="reg_email"></div>
                </div>
                <div>
                  <label for="phone">Phone <span class="hint">optional</span></label>
                  <input id="phone" name="phone" autocomplete="tel" />
                </div>
                <div>
                  <label for="role">I am a</label>
                  <select id="role" name="role">
                    <option value="buyer">Buyer</option>
                    <option value="seller">Seller</option>
                  </select>
                </div>
                <div class="full">
                  <label for="reg_password">Password</label>
                  <input id="reg_password" name="password" type="password" autocomplete="new-password" />
                  <span class="hint">Use at least 8 characters.</span>
                  <div class="field-error" data-error-for="reg_password"></div>
                </div>
              </div>
              <div class="actions">
                <button class="btn" type="submit" id="register-submit">Create account</button>
              </div>
            </form>`
              : `
            <form id="login-form" novalidate>
              <div class="form-grid">
                <div class="full">
                  <label for="email">Email</label>
                  <input id="email" name="email" type="email" autocomplete="username" />
                  <div class="field-error" data-error-for="email"></div>
                </div>
                <div class="full">
                  <label for="password">Password</label>
                  <input id="password" name="password" type="password" autocomplete="current-password" />
                  <div class="field-error" data-error-for="password"></div>
                </div>
              </div>
              <div class="actions">
                <button class="btn" type="submit" id="login-submit">Log in</button>
              </div>
            </form>
            <div class="oauth-split"><span>or</span></div>
            <a class="btn secondary google-btn" id="google-signin" href="${escapeHtml(API.googleStartUrl())}">Sign in with Google</a>
            <p class="muted">New Google accounts choose buyer or seller after Google returns. An existing email and password account is linked only after that password is entered.</p>`
          }
          <p class="muted">Admin accounts are created locally by market staff. Public registration cannot create an admin.</p>
          <p class="auth-legal muted"><a href="/privacy">Privacy policy</a> · <a href="/terms">Terms of use</a></p>
        </section>
      </div>
    `;

    document.getElementById("tab-login").onclick = () => go("/login");
    document.getElementById("tab-register").onclick = () => go("/register");

    const alertBox = document.getElementById("auth-alert");
    const oauthError = parseHash().query.get("oauth_error");
    if (oauthError) {
      alertBox.innerHTML = `<div class="alert error">${escapeHtml(oauthError)}</div>`;
    }
    if (!isRegister) {
      document.getElementById("login-form").onsubmit = async (event) => {
        event.preventDefault();
        const email = requireValue("email", "Email");
        const password = requireValue("password", "Password");
        if (!email || !password) return;
        const btn = document.getElementById("login-submit");
        btn.disabled = true;
        btn.textContent = "Signing in…";
        try {
          const data = await API.login({ email, password });
          API.saveSession(data.access_token, data.user);
          state.user = data.user;
          await refreshUnread();
          go(homeFor(data.user));
        } catch (err) {
          alertBox.innerHTML = `<div class="alert error">${escapeHtml(err.message)}</div>`;
          btn.disabled = false;
          btn.textContent = "Log in";
        }
      };
    } else {
      document.getElementById("register-form").onsubmit = async (event) => {
        event.preventDefault();
        const full_name = requireValue("full_name", "Full name");
        const email = requireValue("reg_email", "Email");
        const password = requireValue("reg_password", "Password");
        const role = document.getElementById("role").value;
        const phone = document.getElementById("phone").value.trim();
        if (!full_name || !email || !password) return;
        if (password.length < 8) {
          fieldError("reg_password", "Password must be at least 8 characters.");
          return;
        }
        const btn = document.getElementById("register-submit");
        btn.disabled = true;
        btn.textContent = "Creating account…";
        try {
          await API.register({ full_name, email, password, role, phone: phone || undefined });
          const data = await API.login({ email, password });
          API.saveSession(data.access_token, data.user);
          state.user = data.user;
          setFlash("success", "Account created. You are now logged in.");
          go(homeFor(data.user));
        } catch (err) {
          alertBox.innerHTML = `<div class="alert error">${escapeHtml(err.message)}</div>`;
          btn.disabled = false;
          btn.textContent = "Create account";
        }
      };
    }
  }

  function requestCard(item, href) {
    return `
      <article class="request-card">
        <header>
          <div>
            <strong>${escapeHtml(item.request_code)}</strong>
            <div class="request-meta">${escapeHtml(item.operation_type === "collect" ? "Collect" : "Bring")} · ${escapeHtml(item.product_name)} · ${escapeHtml(item.quantity)} ${escapeHtml(item.unit || "kg")}</div>
          </div>
          ${statusBadge(item.status)}
        </header>
        <p class="request-meta">Expected ${escapeHtml(item.expected_date)}${item.assigned_date ? " · Scheduled " + escapeHtml(item.assigned_date) + " " + escapeHtml(item.assigned_time_slot || "") : ""}${item.assigned_building ? " · building " + escapeHtml(item.assigned_building.building) : item.assigned_location ? " · " + escapeHtml(item.assigned_location) : ""}${item.assigned_habata ? " · habata " + escapeHtml(item.assigned_habata.name) : item.assigned_habata_team ? " · habata " + escapeHtml(item.assigned_habata_team) : ""}</p>
        <div class="actions">
          <a class="btn secondary" href="${href}">Open</a>
        </div>
      </article>
    `;
  }

  async function renderUserDashboard() {
    loadingView("Loading your dashboard…");
    try {
      const [requestsData, notesData] = await Promise.all([API.listMyRequests(), API.listNotifications()]);
      const requests = requestsData.requests || [];
      const notes = notesData.notifications || [];
      state.unread = notes.filter((n) => !n.is_read).length;
      renderChrome();
      const counts = {
        submitted: requests.filter((r) => r.status === "submitted").length,
        scheduled: requests.filter((r) => r.status === "scheduled").length,
        in_progress: requests.filter((r) => r.status === "in_progress").length,
        unread: state.unread,
      };
      const upcoming = requests.filter((r) => r.status === "scheduled" || r.status === "in_progress");
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>Hello, ${escapeHtml(state.user.full_name)}</h1>
            <p>You are signed in as a ${escapeHtml(state.user.role)}. Send a request when you need to bring goods in or collect them.</p>
          </div>
          <a class="btn" href="#/requests/new">New logistics request</a>
        </div>
        <div class="stats">
          <div class="stat-card"><span>Waiting for review</span><strong>${counts.submitted}</strong></div>
          <div class="stat-card"><span>Scheduled</span><strong>${counts.scheduled}</strong></div>
          <div class="stat-card"><span>In progress</span><strong>${counts.in_progress}</strong></div>
          <div class="stat-card"><span>Unread notices</span><strong>${counts.unread}</strong></div>
        </div>
        <section class="panel">
          <h2>Upcoming schedule</h2>
          ${
            upcoming.length
              ? `<div class="request-list">${upcoming.map((item) => requestCard(item, "#/requests/" + item.id)).join("")}</div>`
              : `<p class="muted">No scheduled visit yet. After staff approve and schedule a request, the date, time, place, and habata team appear here.</p>`
          }
        </section>
        <section class="panel">
          <h2>Recent requests</h2>
          ${
            requests.length
              ? `<div class="request-list">${requests.slice(0, 5).map((item) => requestCard(item, "#/requests/" + item.id)).join("")}</div>`
              : `<div class="empty-state"><p>You have not sent a request yet.</p><a class="btn" href="#/requests/new">Create your first request</a></div>`
          }
        </section>
      `;
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  function slotOptions(selected) {
    return (
      `<option value="">Choose a time slot</option>` +
      TIME_SLOTS.map(
        (slot) => `<option value="${slot}" ${selected === slot ? "selected" : ""}>${slot}</option>`
      ).join("") +
      `<option value="__custom">Other time…</option>`
    );
  }

  async function renderNewRequest() {
    loadingView("Loading the request form…");
    let products = [];
    try {
      const data = await API.listProducts();
      products = data.products || [];
    } catch (err) {
      if (handleAuthError(err)) return;
    }
    appMain.innerHTML = `
      ${takeFlash()}
      <div class="page-title">
        <div>
          <h1>New logistics request</h1>
          <p>Tell the market what you need to bring in or collect. Staff will review it before a time is reserved.</p>
        </div>
      </div>
      <section class="panel">
        <div id="form-alert"></div>
        <form id="request-form" novalidate>
          <div class="form-grid">
            <div>
              <label for="operation_type">What do you need?</label>
              <select id="operation_type">
                <option value="bring">Bring goods to the market</option>
                <option value="collect">Collect goods from the market</option>
              </select>
            </div>
            <div>
              <label for="expected_date">Preferred date</label>
              <input id="expected_date" type="date" />
              <div class="field-error" data-error-for="expected_date"></div>
            </div>
            <div>
              <label for="product_id">Catalogue product <span class="hint">optional</span></label>
              <select id="product_id">
                <option value="">Free-text product</option>
              </select>
              <span class="hint">Stock is tracked only when a catalogue product is chosen. This list does not show quantities.</span>
            </div>
            <div>
              <label for="product_name">Product</label>
              <input id="product_name" />
              <div class="field-error" data-error-for="product_name"></div>
            </div>
            <div>
              <label for="quantity">Quantity</label>
              <input id="quantity" type="number" min="0.01" step="0.01" />
              <div class="field-error" data-error-for="quantity"></div>
            </div>
            <div>
              <label for="unit">Unit</label>
              <input id="unit" value="kg" />
            </div>
            <div>
              <label for="preferred_time_slot">Preferred time slot</label>
              <select id="preferred_time_slot">${slotOptions()}</select>
              <span class="hint">Suggested slots are MVP examples, not confirmed market hours.</span>
            </div>
            <div class="full" id="custom-slot-wrap" hidden>
              <label for="custom_slot">Other preferred time</label>
              <input id="custom_slot" placeholder="For example 07:30" />
            </div>
            <div>
              <label for="vehicle_plate">Vehicle plate <span class="hint">optional</span></label>
              <input id="vehicle_plate" />
            </div>
            <div>
              <label for="vehicle_type">Vehicle type <span class="hint">optional</span></label>
              <input id="vehicle_type" placeholder="Truck, van…" />
            </div>
          </div>
          <div class="actions">
            <button class="btn" type="submit" id="request-submit">Send request</button>
            <a class="btn secondary" href="#/requests">Cancel</a>
          </div>
        </form>
      </section>
    `;
    document.getElementById("expected_date").value = todayISO();
    const productSelect = document.getElementById("product_id");
    products.forEach((item) => {
      const option = document.createElement("option");
      option.value = String(item.id);
      option.textContent = item.name + " · " + item.unit + (item.section ? " · " + item.section.name : "");
      option.dataset.name = item.name;
      option.dataset.unit = item.unit;
      productSelect.appendChild(option);
    });
    productSelect.onchange = () => {
      const selected = productSelect.selectedOptions[0];
      if (!selected || !selected.value) return;
      document.getElementById("product_name").value = selected.dataset.name || "";
      document.getElementById("unit").value = selected.dataset.unit || "kg";
    };
    document.getElementById("preferred_time_slot").onchange = (event) => {
      document.getElementById("custom-slot-wrap").hidden = event.target.value !== "__custom";
    };
    document.getElementById("request-form").onsubmit = async (event) => {
      event.preventDefault();
      const product_name = requireValue("product_name", "Product");
      const expected_date = requireValue("expected_date", "Preferred date");
      const quantityRaw = requireValue("quantity", "Quantity");
      const quantity = Number(quantityRaw);
      if (quantityRaw && (!(quantity > 0) || Number.isNaN(quantity))) {
        fieldError("quantity", "Quantity must be a number greater than zero.");
        return;
      }
      if (!product_name || !expected_date || !quantityRaw) return;
      let preferred = document.getElementById("preferred_time_slot").value;
      if (preferred === "__custom") preferred = document.getElementById("custom_slot").value.trim();
      const payload = {
        operation_type: document.getElementById("operation_type").value,
        product_name,
        quantity,
        unit: document.getElementById("unit").value.trim() || "kg",
        product_id: document.getElementById("product_id").value
          ? Number(document.getElementById("product_id").value)
          : undefined,
        expected_date,
        preferred_time_slot: preferred || undefined,
        vehicle_plate: document.getElementById("vehicle_plate").value.trim() || undefined,
        vehicle_type: document.getElementById("vehicle_type").value.trim() || undefined,
      };
      const btn = document.getElementById("request-submit");
      btn.disabled = true;
      btn.textContent = "Sending…";
      try {
        const data = await API.createRequest(payload);
        setFlash("success", "Request " + data.request.request_code + " was sent and is waiting for review.");
        go("/requests/" + data.request.id);
      } catch (err) {
        if (handleAuthError(err)) return;
        document.getElementById("form-alert").innerHTML = `<div class="alert error">${escapeHtml(err.message)}</div>`;
        btn.disabled = false;
        btn.textContent = "Send request";
      }
    };
  }

  async function renderMyRequests() {
    loadingView("Loading your requests…");
    try {
      const data = await API.listMyRequests();
      const requests = data.requests || [];
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>My requests</h1>
            <p>These are only the requests created with your account.</p>
          </div>
          <a class="btn" href="#/requests/new">New request</a>
        </div>
        ${
          requests.length
            ? `<div class="request-list">${requests.map((item) => requestCard(item, "#/requests/" + item.id)).join("")}</div>`
            : `<div class="empty-state"><p>No requests yet.</p></div>`
        }
      `;
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  function requestDetails(item) {
    return `
      <dl class="detail-grid">
        <div><dt>Code</dt><dd>${dash(item.request_code)}</dd></div>
        <div><dt>Status</dt><dd>${statusBadge(item.status)}</dd></div>
        <div><dt>Operation</dt><dd>${item.operation_type === "collect" ? "Collect" : "Bring"}</dd></div>
        <div><dt>Product</dt><dd>${dash(item.product_name)}</dd></div>
        <div><dt>Quantity</dt><dd>${dash(item.quantity)} ${dash(item.unit)}</dd></div>
        <div><dt>Expected date</dt><dd>${dash(item.expected_date)}</dd></div>
        <div><dt>Preferred time</dt><dd>${dash(item.preferred_time_slot)}</dd></div>
        <div><dt>Vehicle</dt><dd>${dash(item.vehicle_plate)} ${item.vehicle_type ? "· " + escapeHtml(item.vehicle_type) : ""}</dd></div>
        <div><dt>Assigned date</dt><dd>${dash(item.assigned_date)}</dd></div>
        <div><dt>Assigned time</dt><dd>${dash(item.assigned_time_slot)}</dd></div>
        <div><dt>Assigned building</dt><dd>${item.assigned_building ? escapeHtml(item.assigned_building.building + " · " + item.assigned_building.name) : dash(item.assigned_location)}</dd></div>
        <div><dt>Habata team</dt><dd>${item.assigned_habata ? escapeHtml(item.assigned_habata.name + " · " + item.assigned_habata.phone) : dash(item.assigned_habata_team)}</dd></div>
        <div><dt>Rejection reason</dt><dd>${dash(item.rejection_reason)}</dd></div>
        <div><dt>Admin notes</dt><dd>${dash(item.admin_notes)}</dd></div>
        <div><dt>Created</dt><dd>${formatWhen(item.created_at)}</dd></div>
        <div><dt>Updated</dt><dd>${formatWhen(item.updated_at)}</dd></div>
      </dl>
    `;
  }

  async function renderRequestDetail(id) {
    loadingView("Loading request…");
    try {
      const item = isAdmin() ? await API.getAdminRequest(id) : await API.getRequest(id);
      const canCancel = !isAdmin() && item.status === "submitted";
      const scheduleReady = item.status === "scheduled" || item.status === "in_progress" || item.status === "completed";
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>${escapeHtml(item.request_code)}</h1>
            <p>${isAdmin() ? "Admin view of this logistics request." : "Your logistics request."}</p>
          </div>
          <a class="btn secondary" href="${isAdmin() ? "#/admin/requests" : "#/requests"}">Back</a>
        </div>
        ${
          scheduleReady
            ? `<div class="alert info">Scheduled visit: ${dash(item.assigned_date)} · ${dash(item.assigned_time_slot)}${item.assigned_building ? " · building " + escapeHtml(item.assigned_building.building) : item.assigned_location ? " · " + escapeHtml(item.assigned_location) : ""}${item.assigned_habata ? " · habata " + escapeHtml(item.assigned_habata.name) : item.assigned_habata_team ? " · habata " + escapeHtml(item.assigned_habata_team) : ""}</div>`
            : ""
        }
        ${item.status === "approved" ? `<div class="alert info">This request is approved and waiting for a date and time. The schedule is not reserved yet.</div>` : ""}
        <section class="panel">${requestDetails(item)}</section>
        <section class="panel" id="weather-panel">
          <h2>Weather for the visit date</h2>
          <p class="muted" id="weather-body">Loading forecast…</p>
        </section>
        <section class="panel">
          <h2>Assigned building on the map</h2>
          <p class="muted">Bir El Kassaa is shown around an approximate map center. Numbered markers are placeholder buildings, not official positions.</p>
          <div id="request-map" class="map-panel"></div>
        </section>
        <div id="detail-alert"></div>
        ${
          canCancel
            ? `<div class="actions"><button class="btn danger" type="button" id="cancel-btn">Cancel this request</button></div>
               <p class="muted">You can cancel only while the request is still waiting for review. This cancel rule is an MVP assumption.</p>`
            : ""
        }
        ${isAdmin() ? adminActionPanel(item) : ""}
      `;
      if (canCancel) {
        document.getElementById("cancel-btn").onclick = () => confirmCancel(item);
      }
      if (isAdmin()) bindAdminActions(item);
      await paintRequestMap(item);
      await paintRequestWeather(item);
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.status === 404 ? "This request was not found." : err.message);
    }
  }

  function confirmCancel(item) {
    openModal(`
      <h2>Cancel ${escapeHtml(item.request_code)}?</h2>
      <p>The market will be told that you cancelled this request. You cannot undo this from the app.</p>
      <div class="actions">
        <button class="btn danger" type="button" id="confirm-cancel">Yes, cancel it</button>
        <button class="btn secondary" type="button" id="close-modal">Keep request</button>
      </div>
    `);
    document.getElementById("close-modal").onclick = closeModal;
    document.getElementById("confirm-cancel").onclick = async () => {
      const btn = document.getElementById("confirm-cancel");
      btn.disabled = true;
      try {
        await API.cancelRequest(item.id);
        closeModal();
        setFlash("success", "Request cancelled.");
        await refreshUnread();
        render();
      } catch (err) {
        if (handleAuthError(err)) return;
        closeModal();
        document.getElementById("detail-alert").innerHTML = `<div class="alert error">${escapeHtml(err.message)}</div>`;
      }
    };
  }

  function adminActionPanel(item) {
    const blocks = [];
    if (item.status === "submitted") {
      blocks.push(`
        <section class="panel">
          <h2>Review</h2>
          <label for="approve_product_id">Catalogue product id <span class="hint">optional, needed for stock tracking</span></label>
          <input id="approve_product_id" type="number" min="1" value="${item.product_id || ""}" />
          <label for="approve_notes">Notes <span class="hint">optional</span></label>
          <textarea id="approve_notes"></textarea>
          <div class="actions">
            <button class="btn" type="button" id="approve-btn">Approve</button>
            <button class="btn danger" type="button" id="reject-open">Reject with a reason</button>
          </div>
        </section>
      `);
    }
    if (item.status === "approved" || item.status === "scheduled") {
      blocks.push(`
        <section class="panel">
          <h2>${item.status === "scheduled" ? "Update schedule" : "Assign schedule"}</h2>
          <p class="muted">A date and time slot are required. Choose an available placeholder building and a fake habata team. Buyers and sellers do not choose these. Building numbers are placeholders, not official Bir El Kassaa data.</p>
          <div id="assign-alert"></div>
          <div id="holiday-warning"></div>
          <div id="availability-summary" class="muted">Loading availability…</div>
          <form id="assign-form" class="form-grid" novalidate>
            <div>
              <label for="assigned_date">Assigned date</label>
              <input id="assigned_date" type="date" value="${escapeHtml(item.assigned_date || item.expected_date || todayISO())}" />
              <div class="field-error" data-error-for="assigned_date"></div>
            </div>
            <div>
              <label for="assigned_time_slot">Time slot</label>
              <select id="assigned_time_slot">${slotOptions(item.assigned_time_slot)}</select>
              <div class="field-error" data-error-for="assigned_time_slot"></div>
            </div>
            <div class="full" id="assign-custom-wrap" hidden>
              <label for="assign_custom_slot">Other time slot</label>
              <input id="assign_custom_slot" value="${item.assigned_time_slot && !TIME_SLOTS.includes(item.assigned_time_slot) ? escapeHtml(item.assigned_time_slot) : ""}" />
            </div>
            <div>
              <label for="building_id">Placeholder building</label>
              <select id="building_id"><option value="">Loading…</option></select>
              <span class="hint">Unavailable buildings cannot be assigned.</span>
            </div>
            <div>
              <label for="habata_id">Habata team</label>
              <select id="habata_id"><option value="">Loading…</option></select>
              <span class="hint">Names and phones are fake. Unavailable teams cannot be assigned.</span>
            </div>
            <div class="full">
              <p class="muted">Select a numbered placeholder building on the map. Unavailable buildings stay visible and cannot be assigned.</p>
              <div id="assign-map" class="map-panel"></div>
            </div>
            <div class="full">
              <label for="assign_notes">Admin notes</label>
              <textarea id="assign_notes">${escapeHtml(item.admin_notes || "")}</textarea>
            </div>
            <div class="full actions">
              <button class="btn" type="submit" id="assign-btn">Save schedule</button>
            </div>
          </form>
        </section>
      `);
    }
    if (item.status === "scheduled") {
      blocks.push(`<div class="actions"><button class="btn clay" type="button" id="start-btn">Start this visit</button></div>`);
    }
    if (item.status === "in_progress") {
      blocks.push(`<div class="actions"><button class="btn" type="button" id="complete-btn">Mark as completed</button></div>`);
    }
    return blocks.join("");
  }

  function bindAdminActions(item) {
    const approveBtn = document.getElementById("approve-btn");
    if (approveBtn) {
      approveBtn.onclick = async () => {
        approveBtn.disabled = true;
        try {
          const productField = document.getElementById("approve_product_id");
          await API.approveRequest(item.id, {
            admin_notes: document.getElementById("approve_notes").value.trim() || undefined,
            product_id: productField && productField.value ? Number(productField.value) : undefined,
          });
          setFlash("success", "Request approved. You can now assign a schedule.");
          render();
        } catch (err) {
          if (handleAuthError(err)) return;
          document.getElementById("detail-alert").innerHTML = `<div class="alert error">${escapeHtml(err.message)}</div>`;
          approveBtn.disabled = false;
        }
      };
    }
    const rejectOpen = document.getElementById("reject-open");
    if (rejectOpen) {
      rejectOpen.onclick = () => {
        openModal(`
          <h2>Reject ${escapeHtml(item.request_code)}</h2>
          <label for="reject_reason">Reason</label>
          <textarea id="reject_reason"></textarea>
          <div class="field-error" id="reject-error"></div>
          <label for="reject_notes">Notes <span class="hint">optional</span></label>
          <textarea id="reject_notes"></textarea>
          <div class="actions">
            <button class="btn danger" type="button" id="reject-btn">Reject request</button>
            <button class="btn secondary" type="button" id="close-modal">Close</button>
          </div>
        `);
        document.getElementById("close-modal").onclick = closeModal;
        document.getElementById("reject-btn").onclick = async () => {
          const reason = document.getElementById("reject_reason").value.trim();
          if (!reason) {
            document.getElementById("reject-error").textContent = "A rejection reason is required.";
            return;
          }
          try {
            await API.rejectRequest(item.id, {
              reason,
              admin_notes: document.getElementById("reject_notes").value.trim() || undefined,
            });
            closeModal();
            setFlash("success", "Request rejected. The owner will see the reason.");
            render();
          } catch (err) {
            if (handleAuthError(err)) return;
            document.getElementById("reject-error").textContent = err.message;
          }
        };
      };
    }
    const assignForm = document.getElementById("assign-form");
    if (assignForm) {
      const slotSelect = document.getElementById("assigned_time_slot");
      if (item.assigned_time_slot && !TIME_SLOTS.includes(item.assigned_time_slot)) {
        slotSelect.value = "__custom";
        document.getElementById("assign-custom-wrap").hidden = false;
      }
      slotSelect.onchange = () => {
        document.getElementById("assign-custom-wrap").hidden = slotSelect.value !== "__custom";
      };
      fillAssignCatalogs(item);
      const dateInput = document.getElementById("assigned_date");
      const refreshHolidayWarning = async () => {
        const box = document.getElementById("holiday-warning");
        if (!box || !dateInput || !dateInput.value) return;
        try {
          const holiday = await API.checkHoliday(dateInput.value);
          if (holiday.is_public_holiday) {
            box.innerHTML = `<div class="alert conflict">${escapeHtml(holiday.message)}</div>`;
          } else if (holiday.available === false) {
            box.innerHTML = `<div class="alert info">${escapeHtml(holiday.message || "The public holiday calendar could not be loaded. Scheduling still works.")}</div>`;
          } else {
            box.innerHTML = "";
          }
        } catch (err) {
          if (handleAuthError(err)) return;
          box.innerHTML = `<div class="alert info">The public holiday calendar could not be loaded. Scheduling still works.</div>`;
        }
      };
      if (dateInput) {
        dateInput.onchange = refreshHolidayWarning;
        refreshHolidayWarning();
      }
      assignForm.onsubmit = async (event) => {
        event.preventDefault();
        const assigned_date = requireValue("assigned_date", "Assigned date");
        let slot = document.getElementById("assigned_time_slot").value;
        if (slot === "__custom") slot = document.getElementById("assign_custom_slot").value.trim();
        if (!slot) {
          fieldError("assigned_time_slot", "Time slot is required.");
          return;
        }
        fieldError("assigned_time_slot", "");
        if (!assigned_date) return;
        const buildingId = document.getElementById("building_id").value;
        const habataId = document.getElementById("habata_id").value;
        if (!buildingId || !habataId) {
          document.getElementById("assign-alert").innerHTML =
            `<div class="alert error">Choose an available building and habata team.</div>`;
          return;
        }
        const payload = {
          assigned_date,
          assigned_time_slot: slot,
          building_id: Number(buildingId),
          habata_id: Number(habataId),
          admin_notes: document.getElementById("assign_notes").value.trim(),
        };
        const btn = document.getElementById("assign-btn");
        btn.disabled = true;
        try {
          const saved = await API.assignRequest(item.id, payload);
          if (saved.warning) {
            setFlash("success", "Schedule saved. " + saved.warning);
          } else {
            setFlash("success", "Schedule saved. The request is now scheduled.");
          }
          render();
        } catch (err) {
          if (handleAuthError(err)) return;
          const box = document.getElementById("assign-alert");
          if (err.status === 409 && err.body && err.body.conflict_request_id) {
            box.innerHTML = `<div class="alert conflict"><strong>Schedule conflict.</strong> Another scheduled request (#${escapeHtml(err.body.conflict_request_id)}) already uses ${escapeHtml(err.body.assigned_date)} · ${escapeHtml(err.body.assigned_time_slot)} · ${escapeHtml(err.body.assigned_location)}. Choose another slot or location.</div>`;
          } else {
            box.innerHTML = `<div class="alert error">${escapeHtml(err.message)}</div>`;
          }
          btn.disabled = false;
        }
      };
    }
    const startBtn = document.getElementById("start-btn");
    if (startBtn) {
      startBtn.onclick = async () => {
        startBtn.disabled = true;
        try {
          await API.startRequest(item.id);
          setFlash("success", "Request marked as in progress.");
          render();
        } catch (err) {
          if (handleAuthError(err)) return;
          document.getElementById("detail-alert").innerHTML = `<div class="alert error">${escapeHtml(err.message)}</div>`;
          startBtn.disabled = false;
        }
      };
    }
    const completeBtn = document.getElementById("complete-btn");
    if (completeBtn) {
      completeBtn.onclick = async () => {
        completeBtn.disabled = true;
        try {
          await API.completeRequest(item.id);
          setFlash("success", "Request completed.");
          render();
        } catch (err) {
          if (handleAuthError(err)) return;
          document.getElementById("detail-alert").innerHTML = `<div class="alert error">${escapeHtml(err.message)}</div>`;
          completeBtn.disabled = false;
        }
      };
    }
  }

  function optionLabel(available, currentId, id, text) {
    const heldBySelf = currentId && Number(currentId) === Number(id);
    const usable = available || heldBySelf;
    return `<option value="${escapeHtml(id)}" ${heldBySelf ? "selected" : ""} ${usable ? "" : "disabled"}>${escapeHtml(text)}${usable ? "" : " (unavailable)"}</option>`;
  }

  async function fillAssignCatalogs(item) {
    const buildingSelect = document.getElementById("building_id");
    const habataSelect = document.getElementById("habata_id");
    const summary = document.getElementById("availability-summary");
    if (!buildingSelect || !habataSelect) return;
    try {
      const [buildingsData, habataData] = await Promise.all([
        API.listAdminBuildings(),
        API.listHabata(),
      ]);
      const buildings = buildingsData.buildings || [];
      const habata = habataData.habata || [];
      const freeBuildings = buildings.filter((row) => row.available).length;
      const freeHabata = habata.filter((row) => row.available).length;
      if (summary) {
        summary.textContent =
          `${freeBuildings} of ${buildings.length} placeholder buildings available · ${freeHabata} of ${habata.length} fake habata teams available.`;
      }
      buildingSelect.innerHTML =
        `<option value="">Choose a building</option>` +
        buildings
          .map((row) =>
            optionLabel(
              row.available,
              item.assigned_building_id,
              row.id,
              `${row.building} · ${row.name}`
            )
          )
          .join("");
      habataSelect.innerHTML =
        `<option value="">Choose a habata team</option>` +
        habata
          .map((row) =>
            optionLabel(
              row.available,
              item.assigned_habata_id,
              row.id,
              `${row.name} · ${row.phone} · ${row.building}`
            )
          )
          .join("");
      window.MarcheLinkMap.renderMarketMap("assign-map", {
        buildings,
        center: buildingsData.map_center,
        highlightId: item.assigned_building_id,
        selectable: true,
        onSelect: (building) => {
          const current = buildings.find((row) => Number(row.id) === Number(building.id));
          if (!current) return;
          if (!current.available && Number(item.assigned_building_id) !== Number(current.id)) {
            document.getElementById("assign-alert").innerHTML =
              `<div class="alert error">Building ${escapeHtml(current.building)} is unavailable.</div>`;
            return;
          }
          buildingSelect.value = String(current.id);
          document.getElementById("assign-alert").innerHTML = "";
        },
      });
    } catch (err) {
      if (handleAuthError(err)) return;
      if (summary) summary.textContent = err.message;
    }
  }

  async function paintRequestWeather(item) {
    const body = document.getElementById("weather-body");
    if (!body) return;
    try {
      const data = await API.getRequestWeather(item.id);
      if (!data.available) {
        body.innerHTML = `<div class="alert info">${escapeHtml(data.message || "No forecast is available for this date.")}</div>`;
        return;
      }
      const forecast = data.forecast || {};
      body.innerHTML = `
        <div class="alert success">
          ${escapeHtml(data.date)} · ${escapeHtml(forecast.summary || "Forecast")}
          · max ${dash(forecast.temperature_2m_max)}°C
          · min ${dash(forecast.temperature_2m_min)}°C
          · rain ${dash(forecast.precipitation_sum)} mm
          · wind ${dash(forecast.wind_speed_10m_max)} km/h
        </div>
        <p class="muted">Source: Open-Meteo. ${escapeHtml(data.map_center_note || "")}</p>
      `;
    } catch (err) {
      if (handleAuthError(err)) return;
      body.innerHTML = `<div class="alert info">${escapeHtml(err.message || "The weather forecast could not be loaded. The rest of the app still works.")}</div>`;
    }
  }

  async function paintRequestMap(item) {
    try {
      const data = await API.listBuildings();
      window.MarcheLinkMap.renderMarketMap("request-map", {
        buildings: data.buildings || [],
        center: data.map_center,
        highlightId: item.assigned_building_id,
        selectable: false,
      });
    } catch (err) {
      if (handleAuthError(err)) return;
      const box = document.getElementById("request-map");
      if (box) box.innerHTML = `<div class="alert error">${escapeHtml(err.message)}</div>`;
    }
  }

  async function renderMapPage() {
    loadingView("Loading market map…");
    try {
      const [buildingsData, requestsData] = await Promise.all([
        API.listBuildings(),
        isAdmin() ? API.listAdminRequests() : API.listMyRequests(),
      ]);
      const buildings = buildingsData.buildings || [];
      const requests = requestsData.requests || [];
      const assigned = requests.find(
        (item) =>
          item.assigned_building_id &&
          ["scheduled", "in_progress"].includes(item.status)
      );
      const highlightId = isAdmin() ? null : assigned && assigned.assigned_building_id;
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>Bir El Kassaa map</h1>
            <p>Satellite view of the wholesale market area. Numbered markers are placeholder buildings. The map opens on an approximate center, not an official building position.</p>
          </div>
        </div>
        <div class="alert info">${escapeHtml(buildingsData.placeholder_assumption || "")} ${escapeHtml((buildingsData.map_center && buildingsData.map_center.note) || "")}</div>
        ${
          !isAdmin() && assigned
            ? `<div class="alert success">Your assigned building ${escapeHtml(assigned.assigned_building.building)} is highlighted.</div>`
            : ""
        }
        ${
          isAdmin()
            ? `<p class="muted">Click a building to read its number and availability. Assign it from an approved request.</p>`
            : `<p class="muted">Your assigned building is highlighted when a scheduled visit exists.</p>`
        }
        <div id="market-map" class="map-panel"></div>
      `;
      window.MarcheLinkMap.renderMarketMap("market-map", {
        buildings,
        center: buildingsData.map_center,
        highlightId,
        selectable: isAdmin(),
        onSelect: isAdmin()
          ? (building) => {
              toast(
                building.building +
                  (building.available ? " is available." : " is unavailable.")
              );
            }
          : null,
      });
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  async function renderAdminResources() {
    loadingView("Loading building and habata availability…");
    try {
      const [buildingsData, habataData] = await Promise.all([
        API.listAdminBuildings(),
        API.listHabata(),
      ]);
      const buildings = buildingsData.buildings || [];
      const habata = habataData.habata || [];
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>Buildings and habata</h1>
            <p>Admin assignment list. Building numbers are editable placeholders. Habata names and phones are fake.</p>
          </div>
        </div>
        <div class="alert info">${escapeHtml(buildingsData.placeholder_assumption || "Placeholder building data.")}</div>
        <section class="panel">
          <h2>Placeholder buildings</h2>
          <div class="table-wrap"><table>
            <thead><tr><th>Number</th><th>Name</th><th>Phone</th><th>Available</th></tr></thead>
            <tbody>
              ${buildings
                .map(
                  (row) => `<tr>
                    <td data-label="Number">${escapeHtml(row.building)}</td>
                    <td data-label="Name">${escapeHtml(row.name)}</td>
                    <td data-label="Phone">${dash(row.phone)}</td>
                    <td data-label="Available">${row.available ? "Available" : "Unavailable"}</td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table></div>
        </section>
        <section class="panel">
          <h2>Fake habata teams</h2>
          <p class="muted">${escapeHtml(habataData.fake_data_assumption || "")}</p>
          <div class="table-wrap"><table>
            <thead><tr><th>Name</th><th>Phone</th><th>Building</th><th>Available</th></tr></thead>
            <tbody>
              ${habata
                .map(
                  (row) => `<tr>
                    <td data-label="Name">${escapeHtml(row.name)}</td>
                    <td data-label="Phone">${escapeHtml(row.phone)}</td>
                    <td data-label="Building">${escapeHtml(row.building)}</td>
                    <td data-label="Available">${row.available ? "Available" : "Unavailable"}</td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table></div>
        </section>
      `;
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  async function renderNotifications() {
    loadingView("Loading notifications…");
    try {
      const data = await API.listNotifications();
      const notes = data.notifications || [];
      state.unread = notes.filter((n) => !n.is_read).length;
      renderChrome();
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>Notifications</h1>
            <p>In-app messages about your requests. Email and SMS are not part of this MVP.</p>
          </div>
        </div>
        <div id="notes-alert"></div>
        ${
          notes.length
            ? `<div class="notice-list">${notes
                .map(
                  (note) => `
              <article class="notice ${note.is_read ? "" : "unread"}">
                <div>
                  <p>${escapeHtml(note.message)}</p>
                  <div class="muted">${formatWhen(note.created_at)} · Request #${escapeHtml(note.request_id)}</div>
                </div>
                <div class="actions">
                  ${note.is_read ? `<span class="muted">Read</span>` : `<button class="btn secondary" data-read="${note.id}">Mark as read</button>`}
                  <a class="btn ghost" href="${isAdmin() ? "#/admin/requests/" + note.request_id : "#/requests/" + note.request_id}">Open request</a>
                </div>
              </article>`
                )
                .join("")}</div>`
            : `<div class="empty-state"><p>No notifications yet. You will see a notice here after a request is approved, rejected, scheduled, started, completed, or cancelled.</p></div>`
        }
      `;
      appMain.querySelectorAll("[data-read]").forEach((btn) => {
        btn.onclick = async () => {
          btn.disabled = true;
          try {
            await API.markNotificationRead(btn.getAttribute("data-read"));
            toast("Notification marked as read.");
            render();
          } catch (err) {
            if (handleAuthError(err)) return;
            document.getElementById("notes-alert").innerHTML = `<div class="alert error">${escapeHtml(err.message)}</div>`;
            btn.disabled = false;
          }
        };
      });
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  async function renderAdminDashboard() {
    loadingView("Loading admin overview…");
    destroyCharts();
    try {
      const [overview, requestData] = await Promise.all([
        API.getAdminOverview(),
        API.listAdminRequests(),
      ]);
      const requests = requestData.requests || [];
      const counts = overview.request_counts || {};
      const statusValues = [
        Number(counts.submitted || 0),
        Number(counts.approved || 0),
        Number(counts.scheduled || 0),
        Number(counts.in_progress || 0),
        Number(counts.completed || 0),
      ];
      const statusChartTotal = statusValues.reduce((sum, value) => sum + value, 0);
      const stock = overview.stock || {};
      const alerts = overview.alerts || [];
      const products = overview.products || [];
      const today = todayISO();
      const todayBoard = requests.filter(
        (r) => r.assigned_date === today && ["scheduled", "in_progress"].includes(r.status)
      );
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>Admin overview</h1>
            <p>Live request, stock, and shortage figures from the API.</p>
          </div>
          <a class="btn" href="#/admin/board">Open daily board</a>
        </div>
        <div class="stats">
          <div class="stat-card"><span>Waiting for review</span><strong>${counts.submitted || 0}</strong></div>
          <div class="stat-card"><span>Approved, not scheduled</span><strong>${counts.approved || 0}</strong></div>
          <div class="stat-card"><span>Available stock</span><strong>${stock.available || 0}</strong></div>
          <div class="stat-card"><span>Shortage alerts</span><strong>${stock.shortage_alert_count || 0}</strong></div>
        </div>
        <div class="chart-grid">
          <section class="panel chart-card">
            <h2>Requests by status</h2>
            ${
              statusChartTotal
                ? `<canvas id="overview-status-chart" aria-label="Requests by status"></canvas>`
                : `<p class="muted chart-empty">No requests yet.</p>`
            }
          </section>
          <section class="panel chart-card">
            <h2>Stock and shortage</h2>
            <canvas id="overview-stock-chart" aria-label="Stock and shortage"></canvas>
          </section>
        </div>
        <section class="panel">
          <h2>Shortage alerts</h2>
          ${
            alerts.length
              ? `<div class="table-wrap"><table>
                  <thead><tr><th>Product</th><th>Demand</th><th>Available</th><th>Expected supply</th><th>Shortage</th></tr></thead>
                  <tbody>
                    ${alerts.map((item) => `<tr>
                      <td data-label="Product">${escapeHtml(item.product_name)}</td>
                      <td data-label="Demand">${escapeHtml(item.demand)} ${escapeHtml(item.unit || "")}</td>
                      <td data-label="Available">${escapeHtml(item.available)}</td>
                      <td data-label="Expected supply">${escapeHtml(item.expected_supply)}</td>
                      <td data-label="Shortage">${escapeHtml(item.shortage)}</td>
                    </tr>`).join("")}
                  </tbody>
                </table></div>`
              : `<p class="muted">No shortage alerts for catalogue products.</p>`
          }
        </section>
        <section class="panel">
          <h2>Needs attention</h2>
          ${
            requests.filter((r) => r.status === "submitted" || r.status === "approved").length
              ? `<div class="table-wrap"><table>
                  <thead><tr><th>Code</th><th>Product</th><th>Expected</th><th>Status</th><th></th></tr></thead>
                  <tbody>
                    ${requests
                      .filter((r) => r.status === "submitted" || r.status === "approved")
                      .map(
                        (item) => `<tr>
                          <td data-label="Code">${escapeHtml(item.request_code)}</td>
                          <td data-label="Product">${escapeHtml(item.product_name)}</td>
                          <td data-label="Expected">${escapeHtml(item.expected_date)}</td>
                          <td data-label="Status">${statusBadge(item.status)}</td>
                          <td data-label=""><a href="#/admin/requests/${item.id}">Open</a></td>
                        </tr>`
                      )
                      .join("")}
                  </tbody>
                </table></div>`
              : `<p class="muted">No requests waiting for review or a schedule.</p>`
          }
        </section>
        <section class="panel">
          <h2>Today on the board (${escapeHtml(today)})</h2>
          ${
            todayBoard.length
              ? `<div class="request-list">${todayBoard.map((item) => requestCard(item, "#/admin/requests/" + item.id)).join("")}</div>`
              : `<p class="muted">Nothing scheduled or in progress for today.</p>`
          }
        </section>
      `;
      if (statusChartTotal) {
        renderChart("overview-status-chart", {
          type: "bar",
          data: {
            labels: ["Submitted", "Approved", "Scheduled", "In progress", "Completed"],
            datasets: [{
              label: "Requests",
              data: statusValues,
              backgroundColor: "#1f6b4a",
            }],
          },
          options: {
            responsive: true,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
          },
        });
      }
      renderChart("overview-stock-chart", {
        type: "bar",
        data: {
          labels: products.slice(0, 8).map((item) => item.product_name),
          datasets: [
            { label: "Available", data: products.slice(0, 8).map((item) => item.available), backgroundColor: "#1f6b4a" },
            { label: "Shortage", data: products.slice(0, 8).map((item) => item.shortage), backgroundColor: "#b5522a" },
          ],
        },
        options: { responsive: true },
      });
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  async function renderAdminRequests(query) {
    loadingView("Loading all requests…");
    const status = query.get("status") || "";
    const dateField = query.get("date_field") || "either";
    const dateValue = query.get("date") || "";
    try {
      const data = await API.listAdminRequests(status || undefined);
      let requests = data.requests || [];
      if (dateValue) {
        requests = requests.filter((item) => {
          if (dateField === "expected") return item.expected_date === dateValue;
          if (dateField === "assigned") return item.assigned_date === dateValue;
          return item.expected_date === dateValue || item.assigned_date === dateValue;
        });
      }
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>All requests</h1>
            <p>Choose a status, and optionally a date, to find the requests you need.</p>
          </div>
        </div>
        <form class="filters panel" id="filter-form">
          <div>
            <label for="filter_status">Status</label>
            <select id="filter_status">
              <option value="">All statuses</option>
              ${STATUSES.map((s) => `<option value="${s}" ${status === s ? "selected" : ""}>${statusLabel(s)}</option>`).join("")}
            </select>
          </div>
          <div>
            <label for="filter_date_field">Date type</label>
            <select id="filter_date_field">
              <option value="either" ${dateField === "either" ? "selected" : ""}>Expected or assigned</option>
              <option value="expected" ${dateField === "expected" ? "selected" : ""}>Expected date</option>
              <option value="assigned" ${dateField === "assigned" ? "selected" : ""}>Assigned date</option>
            </select>
          </div>
          <div>
            <label for="filter_date">Date</label>
            <input id="filter_date" type="date" value="${escapeHtml(dateValue)}" />
          </div>
          <div class="actions" style="align-items:end">
            <button class="btn" type="submit">Apply filters</button>
            <a class="btn secondary" href="#/admin/requests">Clear</a>
          </div>
        </form>
        <p class="muted">${requests.length} request${requests.length === 1 ? "" : "s"} shown.</p>
        ${
          requests.length
            ? `<div class="table-wrap panel"><table>
                <thead><tr><th>Code</th><th>Owner</th><th>Product</th><th>Expected</th><th>Assigned</th><th>Status</th><th></th></tr></thead>
                <tbody>
                  ${requests
                    .map(
                      (item) => `<tr class="clickable" data-href="#/admin/requests/${item.id}">
                        <td data-label="Code">${escapeHtml(item.request_code)}</td>
                        <td data-label="Owner">User #${escapeHtml(item.user_id)}</td>
                        <td data-label="Product">${escapeHtml(item.product_name)} · ${escapeHtml(item.operation_type)}</td>
                        <td data-label="Expected">${escapeHtml(item.expected_date)}</td>
                        <td data-label="Assigned">${dash(item.assigned_date)} ${item.assigned_time_slot ? escapeHtml(item.assigned_time_slot) : ""}</td>
                        <td data-label="Status">${statusBadge(item.status)}</td>
                        <td data-label=""><a href="#/admin/requests/${item.id}">Open</a></td>
                      </tr>`
                    )
                    .join("")}
                </tbody>
              </table></div>`
            : `<div class="empty-state"><p>No requests match these filters.</p></div>`
        }
      `;
      document.getElementById("filter-form").onsubmit = (event) => {
        event.preventDefault();
        const params = new URLSearchParams();
        const st = document.getElementById("filter_status").value;
        const df = document.getElementById("filter_date_field").value;
        const dv = document.getElementById("filter_date").value;
        if (st) params.set("status", st);
        if (dv) {
          params.set("date", dv);
          params.set("date_field", df);
        }
        go("/admin/requests" + (params.toString() ? "?" + params.toString() : ""));
      };
      appMain.querySelectorAll("tr.clickable").forEach((row) => {
        row.onclick = (event) => {
          if (event.target.closest("a")) return;
          location.hash = row.getAttribute("data-href");
        };
      });
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  async function renderBoard(query) {
    loadingView("Loading daily board…");
    destroyCharts();
    const dateValue = query.get("date") || todayISO();
    try {
      const data = await API.getAdminBoard(dateValue);
      const dayItems = data.requests || [];
      const counts = data.counts || {};
      const habata = data.habata || [];
      const columns = [
        ["scheduled", "Scheduled"],
        ["in_progress", "In progress"],
        ["completed", "Completed"],
      ];
      const conflicts = [];
      const scheduled = dayItems.filter((item) => item.status === "scheduled" && item.assigned_location);
      for (let i = 0; i < scheduled.length; i += 1) {
        for (let j = i + 1; j < scheduled.length; j += 1) {
          const a = scheduled[i];
          const b = scheduled[j];
          if (
            (a.assigned_time_slot || "").trim() === (b.assigned_time_slot || "").trim() &&
            (a.assigned_location || "").trim() === (b.assigned_location || "").trim()
          ) {
            conflicts.push([a, b]);
          }
        }
      }
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>Daily coordination board</h1>
            <p>Requests assigned to one date. Start a scheduled visit, then mark it completed.</p>
          </div>
        </div>
        <form class="panel filters" id="board-form">
          <div>
            <label for="board_date">Board date</label>
            <input id="board_date" type="date" value="${escapeHtml(dateValue)}" />
          </div>
          <div class="actions" style="align-items:end">
            <button class="btn" type="submit">Show day</button>
          </div>
        </form>
        ${
          conflicts.length
            ? `<div class="alert conflict"><strong>Possible conflict on this board.</strong> ${conflicts
                .map(
                  ([a, b]) =>
                    `${escapeHtml(a.request_code)} and ${escapeHtml(b.request_code)} share ${escapeHtml(a.assigned_time_slot)} at ${escapeHtml(a.assigned_location)}.`
                )
                .join(" ")}</div>`
            : `<div class="alert info">Conflict rule used by the API: two scheduled requests cannot share the same date, time slot, and location when a location is set. This is an MVP assumption.</div>`
        }
        <div class="stats">
          <div class="stat-card"><span>Scheduled</span><strong>${counts.scheduled || 0}</strong></div>
          <div class="stat-card"><span>In progress</span><strong>${counts.in_progress || 0}</strong></div>
          <div class="stat-card"><span>Completed</span><strong>${counts.completed || 0}</strong></div>
          <div class="stat-card"><span>Stock movements</span><strong>${data.movement_count || 0}</strong></div>
        </div>
        <section class="panel chart-card">
          <h2>Habata workload</h2>
          ${
            habata.length
              ? `<canvas id="board-habata-chart" aria-label="Habata workload"></canvas>`
              : `<p class="muted">No habata teams are listed.</p>`
          }
        </section>
        <div class="board">
          ${columns
            .map(([status, label]) => {
              const items = dayItems.filter((item) => item.status === status);
              return `<section class="board-col">
                <h2>${label} (${items.length})</h2>
                ${
                  items.length
                    ? items
                        .map(
                          (item) => `<article class="board-item">
                            <strong>${escapeHtml(item.request_code)}</strong>
                            <div class="muted">${escapeHtml(item.assigned_time_slot || "No slot")} · ${dash(item.assigned_location)}</div>
                            <div>${escapeHtml(item.product_name)} · ${escapeHtml(item.operation_type)}</div>
                            <div class="muted">Habata: ${dash(item.assigned_habata_team)}</div>
                            <div class="actions">
                              <a class="btn secondary" href="#/admin/requests/${item.id}">Open</a>
                              ${status === "scheduled" ? `<button class="btn clay" data-start="${item.id}">Start</button>` : ""}
                              ${status === "in_progress" ? `<button class="btn" data-complete="${item.id}">Complete</button>` : ""}
                            </div>
                          </article>`
                        )
                        .join("")
                    : `<p class="muted">None</p>`
                }
              </section>`;
            })
            .join("")}
        </div>
      `;
      document.getElementById("board-form").onsubmit = (event) => {
        event.preventDefault();
        go("/admin/board?date=" + encodeURIComponent(document.getElementById("board_date").value));
      };
      renderChart("board-habata-chart", {
        type: "bar",
        data: {
          labels: habata.map((item) => item.name),
          datasets: [{
            label: "Current workload",
            data: habata.map((item) => item.workload || 0),
            backgroundColor: "#1f6b4a",
          }],
        },
        options: { responsive: true, plugins: { legend: { display: false } } },
      });
      appMain.querySelectorAll("[data-start]").forEach((btn) => {
        btn.onclick = async () => {
          btn.disabled = true;
          try {
            await API.startRequest(btn.getAttribute("data-start"));
            setFlash("success", "Request started.");
            render();
          } catch (err) {
            if (handleAuthError(err)) return;
            toast(err.message, "error");
            btn.disabled = false;
          }
        };
      });
      appMain.querySelectorAll("[data-complete]").forEach((btn) => {
        btn.onclick = async () => {
          btn.disabled = true;
          try {
            await API.completeRequest(btn.getAttribute("data-complete"));
            setFlash("success", "Request completed.");
            render();
          } catch (err) {
            if (handleAuthError(err)) return;
            toast(err.message, "error");
            btn.disabled = false;
          }
        };
      });
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  function renderForbidden() {
    appMain.innerHTML = `
      <div class="error-panel">
        <h1>This page is not available for your account</h1>
        <p>Buyer and seller accounts cannot open admin pages. Admin accounts use the admin desk.</p>
        <a class="btn" href="#${homeFor(state.user)}">Go to your dashboard</a>
      </div>
    `;
  }

  function oauthShell(title, body) {
    header.hidden = true;
    banner.hidden = true;
    appMain.innerHTML = `
      <div class="auth-brand">
        <span class="brand-mark" aria-hidden="true">ML</span>
        <div>
          <strong>MarchéLink</strong>
          <div class="muted">Bir El Kassaa wholesale market logistics</div>
        </div>
      </div>
      <section class="auth-card oauth-card">
        <h1>${escapeHtml(title)}</h1>
        <div id="auth-alert"></div>
        ${body}
        <p class="muted"><a href="#/login">Back to log in</a></p>
      </section>
    `;
  }

  async function finishGoogleSession(data) {
    API.saveSession(data.access_token, data.user);
    state.user = data.user;
    await refreshUnread();
    go(homeFor(data.user));
  }

  async function renderGoogleComplete(query) {
    const ticket = query.get("ticket") || "";
    oauthShell("Finishing Google sign-in", `<p class="loading">Checking the Google sign-in…</p>`);
    if (!ticket) {
      document.getElementById("auth-alert").innerHTML =
        `<div class="alert error">Google sign-in ticket is missing.</div>`;
      return;
    }
    try {
      const data = await API.googleSession(ticket);
      await finishGoogleSession(data);
    } catch (err) {
      document.getElementById("auth-alert").innerHTML =
        `<div class="alert error">${escapeHtml(err.message)}</div>`;
    }
  }

  function renderGoogleRole(query) {
    const ticket = query.get("ticket") || "";
    oauthShell(
      "Choose your role",
      `
        <p>This Google account is new to MarchéLink. Choose buyer or seller. Google sign-in cannot create an admin.</p>
        <form id="google-role-form" novalidate>
          <label for="google_role">I am a</label>
          <select id="google_role" name="role">
            <option value="buyer">Buyer</option>
            <option value="seller">Seller</option>
          </select>
          <div class="actions">
            <button class="btn" type="submit" id="google-role-submit">Continue</button>
          </div>
        </form>
      `
    );
    document.getElementById("google-role-form").onsubmit = async (event) => {
      event.preventDefault();
      const btn = document.getElementById("google-role-submit");
      btn.disabled = true;
      try {
        const data = await API.googleComplete({
          ticket,
          role: document.getElementById("google_role").value,
        });
        await finishGoogleSession(data);
      } catch (err) {
        document.getElementById("auth-alert").innerHTML =
          `<div class="alert error">${escapeHtml(err.message)}</div>`;
        btn.disabled = false;
      }
    };
  }

  function renderGoogleLink(query) {
    const ticket = query.get("ticket") || "";
    oauthShell(
      "Confirm your existing account",
      `
        <p>Google returned an email that already belongs to a MarchéLink account. Enter that account's email and password to link Google. Matching email alone does not sign you in.</p>
        <form id="google-link-form" novalidate>
          <div class="form-grid">
            <div class="full">
              <label for="link_email">Email</label>
              <input id="link_email" name="email" type="email" autocomplete="username" />
              <div class="field-error" data-error-for="link_email"></div>
            </div>
            <div class="full">
              <label for="link_password">Password</label>
              <input id="link_password" name="password" type="password" autocomplete="current-password" />
              <div class="field-error" data-error-for="link_password"></div>
            </div>
          </div>
          <div class="actions">
            <button class="btn" type="submit" id="google-link-submit">Link Google and log in</button>
          </div>
        </form>
      `
    );
    document.getElementById("google-link-form").onsubmit = async (event) => {
      event.preventDefault();
      const email = requireValue("link_email", "Email");
      const password = requireValue("link_password", "Password");
      if (!email || !password) return;
      const btn = document.getElementById("google-link-submit");
      btn.disabled = true;
      try {
        const data = await API.googleLink({ ticket, email, password });
        await finishGoogleSession(data);
      } catch (err) {
        document.getElementById("auth-alert").innerHTML =
          `<div class="alert error">${escapeHtml(err.message)}</div>`;
        btn.disabled = false;
      }
    };
  }

  async function ensureSession() {
    if (!API.getToken()) {
      state.user = null;
      return false;
    }
    try {
      const me = await API.me();
      state.user = me;
      API.saveSession(API.getToken(), me);
      return true;
    } catch (err) {
      if (err.authExpired || err.status === 401 || err.status === 422) {
        state.user = null;
        return false;
      }
      throw err;
    }
  }

  async function renderAdminStock(query) {
    loadingView("Loading stock…");
    const level = query.get("level") || "product";
    const sectionId = query.get("section_id") || "";
    const page = query.get("page") || "1";
    try {
      const params = new URLSearchParams({ level, page, per_page: "20" });
      if (sectionId) params.set("section_id", sectionId);
      const [stock, sections] = await Promise.all([
        API.listStock("?" + params.toString()),
        API.listAdminSections(),
      ]);
      const rows = stock.stock || [];
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>Stock</h1>
            <p>Physical, reserved, available, and expected incoming quantities. Admin only.</p>
          </div>
          <a class="btn secondary" href="#/admin/movements">Movement history</a>
        </div>
        <form class="filters panel" id="stock-filter">
          <div>
            <label for="stock_level">Level</label>
            <select id="stock_level">
              ${["product", "building", "section", "market"].map((item) => `<option value="${item}" ${level === item ? "selected" : ""}>${item}</option>`).join("")}
            </select>
          </div>
          <div>
            <label for="stock_section">Section</label>
            <select id="stock_section">
              <option value="">All sections</option>
              ${(sections.sections || []).map((item) => `<option value="${item.id}" ${String(item.id) === sectionId ? "selected" : ""}>${escapeHtml(item.name)}</option>`).join("")}
            </select>
          </div>
          <div class="actions" style="align-items:end">
            <button class="btn" type="submit">Apply filters</button>
          </div>
        </form>
        <form class="panel" id="stock-adjust">
          <h2>Adjust physical stock</h2>
          <div class="form-grid">
            <div>
              <label for="adjust_product_id">Product id</label>
              <input id="adjust_product_id" type="number" min="1" />
            </div>
            <div>
              <label for="adjust_delta">Quantity change</label>
              <input id="adjust_delta" type="number" step="0.01" />
            </div>
          </div>
          <div class="actions"><button class="btn" type="submit">Save adjustment</button></div>
        </form>
        ${
          rows.length
            ? `<div class="table-wrap panel"><table>
                <thead><tr><th>Item</th><th>Physical</th><th>Reserved</th><th>Available</th><th>Expected incoming</th></tr></thead>
                <tbody>
                  ${rows.map((row) => `<tr>
                    <td data-label="Item">${escapeHtml(row.product_name || row.section_name || row.building || row.level || "Market")}</td>
                    <td data-label="Physical">${escapeHtml(row.physical_qty)}</td>
                    <td data-label="Reserved">${escapeHtml(row.reserved_qty)}</td>
                    <td data-label="Available">${escapeHtml(row.available_qty)}</td>
                    <td data-label="Expected incoming">${escapeHtml(row.expected_incoming == null ? "—" : row.expected_incoming)}</td>
                  </tr>`).join("")}
                </tbody>
              </table></div>
              <div class="pager">
                <span class="muted">Page ${stock.page} of ${stock.pages || 1} · ${stock.total} rows</span>
              </div>`
            : `<div class="empty-state"><p>No stock rows match these filters.</p></div>`
        }
      `;
      document.getElementById("stock-filter").onsubmit = (event) => {
        event.preventDefault();
        go("/admin/stock" + queryFromForm([["level", "stock_level"], ["section_id", "stock_section"]]));
      };
      document.getElementById("stock-adjust").onsubmit = async (event) => {
        event.preventDefault();
        try {
          await API.adjustStock({
            product_id: Number(document.getElementById("adjust_product_id").value),
            quantity_delta: Number(document.getElementById("adjust_delta").value),
            notes: "Admin dashboard adjustment",
          });
          setFlash("success", "Stock adjusted.");
          render();
        } catch (err) {
          if (handleAuthError(err)) return;
          toast(err.message, "error");
        }
      };
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  async function renderAdminMovements(query) {
    loadingView("Loading movement history…");
    const page = query.get("page") || "1";
    const movementType = query.get("movement_type") || "";
    try {
      const params = new URLSearchParams({ page, per_page: "20" });
      if (movementType) params.set("movement_type", movementType);
      if (query.get("product_id")) params.set("product_id", query.get("product_id"));
      const data = await API.listMovements("?" + params.toString());
      const rows = data.movements || [];
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>Stock movements</h1>
            <p>Auditable history with filters and pagination.</p>
          </div>
        </div>
        <form class="filters panel" id="movement-filter">
          <div>
            <label for="movement_type">Type</label>
            <select id="movement_type">
              <option value="">All types</option>
              ${["inbound", "reserve", "release", "outbound", "adjust"].map((item) => `<option value="${item}" ${movementType === item ? "selected" : ""}>${item}</option>`).join("")}
            </select>
          </div>
          <div>
            <label for="movement_product">Product id</label>
            <input id="movement_product" value="${escapeHtml(query.get("product_id") || "")}" />
          </div>
          <div class="actions" style="align-items:end">
            <button class="btn" type="submit">Apply filters</button>
          </div>
        </form>
        ${
          rows.length
            ? `<div class="table-wrap panel"><table>
                <thead><tr><th>When</th><th>Type</th><th>Product</th><th>Qty</th><th>Physical after</th><th>Reserved after</th></tr></thead>
                <tbody>
                  ${rows.map((row) => `<tr>
                    <td data-label="When">${formatWhen(row.created_at)}</td>
                    <td data-label="Type">${escapeHtml(row.movement_type)}</td>
                    <td data-label="Product">${escapeHtml(row.product_name || row.product_id)}</td>
                    <td data-label="Qty">${escapeHtml(row.quantity)}</td>
                    <td data-label="Physical after">${escapeHtml(row.physical_after)}</td>
                    <td data-label="Reserved after">${escapeHtml(row.reserved_after)}</td>
                  </tr>`).join("")}
                </tbody>
              </table></div>
              <p class="muted">Page ${data.page} of ${data.pages || 1} · ${data.total} movements</p>`
            : `<div class="empty-state"><p>No movements match these filters.</p></div>`
        }
      `;
      document.getElementById("movement-filter").onsubmit = (event) => {
        event.preventDefault();
        go("/admin/movements" + queryFromForm([["movement_type", "movement_type"], ["product_id", "movement_product"]]));
      };
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  async function renderAdminIntelligence(query) {
    loadingView("Loading intelligence…");
    destroyCharts();
    try {
      const params = new URLSearchParams();
      if (query.get("section_id")) params.set("section_id", query.get("section_id"));
      const suffix = params.toString() ? "?" + params.toString() : "";
      const [intel, sections] = await Promise.all([
        API.getIntelligence(suffix),
        API.listAdminSections(),
      ]);
      const rows = intel.products || [];
      const totals = intel.totals || {};
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>Intelligence</h1>
            <p>Supply, demand, stock, expected supply, and shortage. Planning view only.</p>
          </div>
        </div>
        <form class="filters panel" id="intel-filter">
          <div>
            <label for="intel_section">Section</label>
            <select id="intel_section">
              <option value="">All sections</option>
              ${(sections.sections || []).map((item) => `<option value="${item.id}" ${String(item.id) === (query.get("section_id") || "") ? "selected" : ""}>${escapeHtml(item.name)}</option>`).join("")}
            </select>
          </div>
          <div class="actions" style="align-items:end"><button class="btn" type="submit">Apply filters</button></div>
        </form>
        <div class="stats">
          <div class="stat-card"><span>Demand</span><strong>${totals.demand || 0}</strong></div>
          <div class="stat-card"><span>Available</span><strong>${totals.available || 0}</strong></div>
          <div class="stat-card"><span>Expected supply</span><strong>${totals.expected_supply || 0}</strong></div>
          <div class="stat-card"><span>Shortage</span><strong>${totals.shortage || 0}</strong></div>
        </div>
        <section class="panel chart-card">
          <h2>Demand against available stock</h2>
          ${rows.length ? `<canvas id="intel-chart" aria-label="Demand against available stock"></canvas>` : `<p class="muted">No catalogue products to chart.</p>`}
        </section>
        ${
          rows.length
            ? `<div class="table-wrap panel"><table>
                <thead><tr><th>Product</th><th>Supply</th><th>Demand</th><th>In stock</th><th>Reserved</th><th>Available</th><th>Expected supply</th><th>Shortage</th></tr></thead>
                <tbody>
                  ${rows.map((row) => `<tr>
                    <td data-label="Product">${escapeHtml(row.product_name)}</td>
                    <td data-label="Supply">${escapeHtml(row.supply)}</td>
                    <td data-label="Demand">${escapeHtml(row.demand)}</td>
                    <td data-label="In stock">${escapeHtml(row.in_stock)}</td>
                    <td data-label="Reserved">${escapeHtml(row.reserved)}</td>
                    <td data-label="Available">${escapeHtml(row.available)}</td>
                    <td data-label="Expected supply">${escapeHtml(row.expected_supply)}</td>
                    <td data-label="Shortage">${escapeHtml(row.shortage)}</td>
                  </tr>`).join("")}
                </tbody>
              </table></div>`
            : `<div class="empty-state"><p>No intelligence rows yet. Add catalogue products first.</p></div>`
        }
      `;
      document.getElementById("intel-filter").onsubmit = (event) => {
        event.preventDefault();
        go("/admin/intelligence" + queryFromForm([["section_id", "intel_section"]]));
      };
      renderChart("intel-chart", {
        type: "bar",
        data: {
          labels: rows.map((item) => item.product_name),
          datasets: [
            { label: "Demand", data: rows.map((item) => item.demand), backgroundColor: "#b5522a" },
            { label: "Available", data: rows.map((item) => item.available), backgroundColor: "#1f6b4a" },
          ],
        },
        options: { responsive: true },
      });
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  async function renderAdminCatalogue() {
    loadingView("Loading catalogue…");
    try {
      const [sections, products, units, habata] = await Promise.all([
        API.listAdminSections(),
        API.listAdminProducts("?per_page=100"),
        API.listAdminUnits(),
        API.listAdminHabata(),
      ]);
      appMain.innerHTML = `
        ${takeFlash()}
        <div class="page-title">
          <div>
            <h1>Catalogue</h1>
            <p>Sections, units, and products. Rules stay configurable and are not confirmed market hours.</p>
          </div>
        </div>
        <section class="panel">
          <h2>Add a section</h2>
          <form id="section-form" class="form-grid">
            <div><label for="section_code">Code</label><input id="section_code" /></div>
            <div><label for="section_name">Name</label><input id="section_name" /></div>
            <div class="full"><button class="btn" type="submit">Create section</button></div>
          </form>
          <div class="table-wrap" style="margin-top:12px"><table>
            <thead><tr><th>Code</th><th>Name</th><th>Active</th></tr></thead>
            <tbody>
              ${(sections.sections || []).map((item) => `<tr>
                <td data-label="Code">${escapeHtml(item.code)}</td>
                <td data-label="Name">${escapeHtml(item.name)}</td>
                <td data-label="Active">${item.is_active ? "Yes" : "No"}</td>
              </tr>`).join("") || `<tr><td colspan="3">No sections yet.</td></tr>`}
            </tbody>
          </table></div>
        </section>
        <section class="panel">
          <h2>Add a product</h2>
          <form id="product-form" class="form-grid">
            <div><label for="product_code">Code</label><input id="product_code" /></div>
            <div><label for="catalogue_product_name">Name</label><input id="catalogue_product_name" /></div>
            <div>
              <label for="product_unit">Unit</label>
              <select id="product_unit">${(units.units || []).map((item) => `<option value="${escapeHtml(item.code)}">${escapeHtml(item.label)}</option>`).join("")}</select>
            </div>
            <div>
              <label for="product_section">Section</label>
              <select id="product_section">${(sections.sections || []).map((item) => `<option value="${item.id}">${escapeHtml(item.name)}</option>`).join("")}</select>
            </div>
            <div class="full"><button class="btn" type="submit">Create product</button></div>
          </form>
          ${
            (products.products || []).length
              ? `<div class="table-wrap" style="margin-top:12px"><table>
                  <thead><tr><th>Id</th><th>Code</th><th>Name</th><th>Unit</th><th>Section</th></tr></thead>
                  <tbody>
                    ${(products.products || []).map((item) => `<tr>
                      <td data-label="Id">${escapeHtml(item.id)}</td>
                      <td data-label="Code">${escapeHtml(item.code)}</td>
                      <td data-label="Name">${escapeHtml(item.name)}</td>
                      <td data-label="Unit">${escapeHtml(item.unit)}</td>
                      <td data-label="Section">${escapeHtml(item.section ? item.section.name : item.section_id)}</td>
                    </tr>`).join("")}
                  </tbody>
                </table></div>`
              : `<p class="muted">No products yet.</p>`
          }
        </section>
        <section class="panel">
          <h2>Habata workload</h2>
          <p class="muted">A blank concurrent-job cap means this app does not invent a one-job limit.</p>
          <div class="table-wrap"><table>
            <thead><tr><th>Team</th><th>Workload</th><th>Cap</th><th>On duty</th></tr></thead>
            <tbody>
              ${(habata.habata || []).map((item) => `<tr>
                <td data-label="Team">${escapeHtml(item.name)}</td>
                <td data-label="Workload">${escapeHtml(item.workload)}</td>
                <td data-label="Cap">${item.max_concurrent_jobs == null ? "Not set" : escapeHtml(item.max_concurrent_jobs)}</td>
                <td data-label="On duty">${item.available ? "Yes" : "No"}</td>
              </tr>`).join("")}
            </tbody>
          </table></div>
        </section>
      `;
      document.getElementById("section-form").onsubmit = async (event) => {
        event.preventDefault();
        try {
          await API.createSection({
            code: document.getElementById("section_code").value,
            name: document.getElementById("section_name").value,
            rules: { configurable: true },
          });
          setFlash("success", "Section created.");
          render();
        } catch (err) {
          if (handleAuthError(err)) return;
          toast(err.message, "error");
        }
      };
      document.getElementById("product-form").onsubmit = async (event) => {
        event.preventDefault();
        try {
          await API.createProduct({
            code: document.getElementById("product_code").value,
            name: document.getElementById("catalogue_product_name").value,
            unit: document.getElementById("product_unit").value,
            section_id: Number(document.getElementById("product_section").value),
          });
          setFlash("success", "Product created.");
          render();
        } catch (err) {
          if (handleAuthError(err)) return;
          toast(err.message, "error");
        }
      };
    } catch (err) {
      if (!handleAuthError(err)) errorView(err.message);
    }
  }

  async function render() {
    header.classList.remove("nav-open");
    navToggle.setAttribute("aria-expanded", "false");
    const { path, query } = parseHash();
    const publicRoutes = path === "/" || path === "/login" || path === "/register";
    const oauthRoutes =
      path === "/oauth/complete" || path === "/oauth/role" || path === "/oauth/link";

    if (oauthRoutes) {
      if (path === "/oauth/complete") return renderGoogleComplete(query);
      if (path === "/oauth/role") return renderGoogleRole(query);
      return renderGoogleLink(query);
    }

    if (publicRoutes) {
      if (API.getToken()) {
        try {
          const ok = await ensureSession();
          if (ok) {
            go(homeFor(state.user));
            return;
          }
        } catch (_err) {
          API.clearSession();
        }
      }
      renderAuth(path === "/register" ? "register" : "login");
      return;
    }

    loadingView("Checking your session…");
    let ok = false;
    try {
      ok = await ensureSession();
    } catch (err) {
      errorView(err.message);
      return;
    }
    if (!ok) {
      setFlash("error", "Please log in to continue. If you were already signed in, the session may have expired.");
      go("/login");
      return;
    }

    await refreshUnread();
    renderChrome();

    if (path.startsWith("/admin") && !isAdmin()) {
      renderForbidden();
      return;
    }
    if (!isAdmin() && (path === "/dashboard" || path === "/requests" || path === "/requests/new" || path.startsWith("/requests/"))) {
      /* buyer/seller routes */
    } else if (isAdmin() && (path === "/dashboard" || path === "/requests" || path === "/requests/new" || /^\/requests\/\d+$/.test(path))) {
      go(path === "/dashboard" ? "/admin" : path.replace("/requests", "/admin/requests"));
      return;
    }

    if (path === "/dashboard") return renderUserDashboard();
    if (path === "/requests/new") return renderNewRequest();
    if (path === "/requests") return renderMyRequests();
    const userDetail = path.match(/^\/requests\/(\d+)$/);
    if (userDetail) return renderRequestDetail(userDetail[1]);
    if (path === "/notifications") return renderNotifications();
    if (path === "/map") return renderMapPage();
    if (path === "/admin") return renderAdminDashboard();
    if (path === "/admin/requests") return renderAdminRequests(query);
    const adminDetail = path.match(/^\/admin\/requests\/(\d+)$/);
    if (adminDetail) return renderRequestDetail(adminDetail[1]);
    if (path === "/admin/board") return renderBoard(query);
    if (path === "/admin/resources") return renderAdminResources();
    if (path === "/admin/stock") return renderAdminStock(query);
    if (path === "/admin/movements") return renderAdminMovements(query);
    if (path === "/admin/intelligence") return renderAdminIntelligence(query);
    if (path === "/admin/catalogue") return renderAdminCatalogue();
    if (path === "/admin/map") return renderMapPage();

    errorView("This page does not exist.");
  }

  navToggle.onclick = () => {
    const open = header.classList.toggle("nav-open");
    navToggle.setAttribute("aria-expanded", open ? "true" : "false");
  };
  modalRoot.addEventListener("click", (event) => {
    if (event.target === modalRoot) closeModal();
  });
  window.addEventListener("hashchange", render);
  window.addEventListener("DOMContentLoaded", () => {
    if (!location.hash) location.hash = API.getToken() ? "#/dashboard" : "#/login";
    else render();
  });
})();
