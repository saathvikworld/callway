const API_BASE =
  window.location.protocol === "file:" || (window.location.port && window.location.port !== "8000")
    ? "http://127.0.0.1:8000"
    : "";

const state = {
  token: localStorage.getItem("ai_caller_token") || "",
  user: null,
  authMode: "login",
  shops: [],
  tasks: [],
  routes: [],
  family: null,
  reminders: [],
  streets: [],
  streetPurchases: [],
  activeStreetDiscovery: null,
  latestAlert: null,
  latestRouteAlert: null,
  shopMap: null,
  shopPickMarker: null,
  journeyMap: null,
  journeyUserMarker: null,
  journeyRouteLine: null,
  gpsWatchId: null,
  isLiveGps: false,
};

const DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];

const CALLWAY_LOGOS = [
  {
    id: "callway-official",
    name: "CallWay Icon",
    subtitle: "Your Brand Pin",
    src: "assets/callway-logo-callway.svg",
  },
  {
    id: "callway-full",
    name: "CallWay Full",
    subtitle: "Wordmark Badge",
    src: "assets/callway-logo-brand.jpg",
  },
  {
    id: "pin-wave",
    name: "Pin & Wave",
    subtitle: "Studio Gradient",
    src: "assets/callway-logo.svg",
  },
  {
    id: "route-c",
    name: "Route Ribbon",
    subtitle: "Teal & Cobalt",
    src: "assets/callway-logo-route.svg",
  },
  {
    id: "sonar-call",
    name: "Sonar Alert",
    subtitle: "Coral & Amber",
    src: "assets/callway-logo-sonar.svg",
  },
  {
    id: "minimal-cw",
    name: "Minimal CW",
    subtitle: "Obsidian Mono",
    src: "assets/callway-logo-minimal.svg",
  },
];

function setLogo(logoId) {
  const found = CALLWAY_LOGOS.find((l) => l.id === logoId) || CALLWAY_LOGOS[0];
  localStorage.setItem("callway_logo_v2", found.id);
  document.querySelectorAll(".logo-img").forEach((img) => {
    img.src = found.src;
  });
  const fav = document.getElementById("app-favicon");
  if (fav) fav.href = found.src;
  renderLogoPickers(found.id);
}

function renderLogoPickers(activeId) {
  const html = CALLWAY_LOGOS.map(
    (l) => `
    <button type="button" class="logo-option-card ${l.id === activeId ? "active" : ""}" onclick="setLogo('${l.id}')">
      <img src="${l.src}" alt="${escapeHtml(l.name)}" />
      <span class="logo-option-title">${escapeHtml(l.name)}</span>
      <span class="logo-option-sub">${escapeHtml(l.subtitle)}</span>
    </button>`
  ).join("");

  ["splash-logo-picker", "settings-logo-picker"].forEach((elId) => {
    const el = document.getElementById(elId);
    if (el) el.innerHTML = html;
  });
}

function openLogoSettings() {
  navigateTo("settings");
  const el = document.getElementById("logo-selector-card");
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
}

function setTheme(themeName) {
  const allowed = ["apple", "apple-dark"];
  const chosen = allowed.includes(themeName) ? themeName : "apple";
  document.documentElement.setAttribute("data-theme", chosen);
  localStorage.setItem("ai_caller_theme_v2", chosen);
  document.querySelectorAll(".theme-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.themeChoice === chosen);
  });
}

(function initTheme() {
  setTheme(localStorage.getItem("ai_caller_theme_v2") || "apple");
  setLogo(localStorage.getItem("callway_logo_v2") || "callway-official");
})();

document.addEventListener("DOMContentLoaded", () => {
  if (state.token) {
    enterAppFromSplash();
  }
});

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.style.display = "block";
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => {
    el.style.display = "none";
  }, 4200);
}

const IS_STATIC_HOST =
  window.location.protocol === "file:" || window.location.hostname.endsWith("github.io");

async function apiFetch(path, options = {}) {
  if (IS_STATIC_HOST && window.CallWayStaticEngine) {
    return window.CallWayStaticEngine.handle(path, options, state.token);
  }
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  if (state.token) {
    headers["Authorization"] = `Bearer ${state.token}`;
  }
  try {
    const resp = await fetch(`${API_BASE}${path}`, { ...options, headers });
    if (resp.status === 204) return null;
    if ((resp.status === 404 || resp.status === 405) && window.CallWayStaticEngine && path.startsWith("/api/")) {
      return window.CallWayStaticEngine.handle(path, options, state.token);
    }
    const data = await resp.json().catch(() => ({}));
    if (!resp.ok) {
      throw new Error(data.detail || `Request failed (${resp.status})`);
    }
    return data;
  } catch (err) {
    if (window.CallWayStaticEngine && path.startsWith("/api/") && err instanceof TypeError) {
      return window.CallWayStaticEngine.handle(path, options, state.token);
    }
    throw err;
  }
}

function enterAppFromSplash() {
  document.getElementById("screen-splash").classList.remove("active");
  document.getElementById("app-topbar").classList.remove("hidden");
  document.getElementById("app-main").classList.remove("hidden");
  if (state.token) {
    bootstrapAuthenticatedApp();
  } else {
    showAuthScreen();
  }
}

function showAuthScreen() {
  document.getElementById("app-bottom-nav").classList.add("hidden");
  document.getElementById("quick-pills").classList.add("hidden");
  activateScreen("auth");
}

function toggleAuthMode(mode) {
  state.authMode = mode;
  document.getElementById("register-fields").classList.toggle("hidden", mode === "login");
  document.getElementById("auth-submit-btn").textContent = mode === "login" ? "Sign In" : "Create Account";
}

async function quickLogin(email, password) {
  document.getElementById("auth-email").value = email;
  document.getElementById("auth-password").value = password;
  toggleAuthMode("login");
  await performAuth();
}

async function handleAuthSubmit(e) {
  e.preventDefault();
  await performAuth();
}

async function performAuth() {
  try {
    const email = document.getElementById("auth-email").value.trim();
    const password = document.getElementById("auth-password").value;
    let res;
    if (state.authMode === "register") {
      const name = document.getElementById("auth-name").value.trim() || "New User";
      const family_role = document.getElementById("auth-role").value;
      res = await apiFetch("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({ name, email, password, family_role }),
      });
    } else {
      res = await apiFetch("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
    }
    state.token = res.access_token;
    state.user = res.user;
    localStorage.setItem("ai_caller_token", state.token);
    await bootstrapAuthenticatedApp();
  } catch (err) {
    showToast(err.message);
  }
}

async function bootstrapAuthenticatedApp() {
  try {
    state.user = await apiFetch("/api/auth/me");
    document.getElementById("topbar-user-label").textContent = `${state.user.name} · ${state.user.family_role}`;
    document.getElementById("app-bottom-nav").classList.remove("hidden");
    document.getElementById("quick-pills").classList.remove("hidden");
    await refreshAllData();
    navigateTo("home");
  } catch (err) {
    localStorage.removeItem("ai_caller_token");
    state.token = "";
    showAuthScreen();
  }
}

async function refreshAllData() {
  const [shops, tasks, routes, famResp, reminders, streets, streetPurchases] = await Promise.all([
    apiFetch("/api/shops"),
    apiFetch("/api/tasks"),
    apiFetch("/api/routes"),
    apiFetch("/api/family"),
    apiFetch("/api/journey/reminders"),
    apiFetch("/api/streets"),
    apiFetch("/api/streets/purchases"),
  ]);
  state.shops = shops;
  state.tasks = tasks;
  state.routes = routes;
  state.family = famResp.family;
  state.reminders = reminders;
  state.streets = streets;
  state.streetPurchases = streetPurchases;

  renderHomeDashboard();
  renderTaskSelects();
  renderPersonalTasks();
  renderFamilyScreen();
  renderShopsList();
  renderShopTimingsSelector();
  renderStreetPurchases();
  renderSavedRoutes();
  renderCompletedTasks();
  renderReminderHistory();
  renderSettingsForm();
}

function activateScreen(name) {
  document.querySelectorAll(".screen").forEach((s) => s.classList.remove("active"));
  const target = document.getElementById(`screen-${name}`);
  if (target) target.classList.add("active");

  document.querySelectorAll(".pill").forEach((p) => {
    p.classList.toggle("active", p.dataset.screen === name);
  });
  document.querySelectorAll(".nav-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.nav === name);
  });
}

function navigateTo(name) {
  activateScreen(name);
  if (name === "shop-map") {
    setTimeout(initOrRefreshShopMap, 60);
  } else if (name === "journey") {
    setTimeout(initOrRefreshJourneyMap, 60);
  }
}

function renderTaskCard(t) {
  const isCompleted = t.status === "completed";
  const badgeClass = isCompleted ? "badge success" : t.is_family_shared ? "badge danger" : "badge indigo";
  const badgeLabel = t.is_family_shared ? `From ${t.created_by_name}` : "Personal";
  const itemsHtml = (t.items || []).map((i) => `<span class="chip">${escapeHtml(i)}</span>`).join("");
  const timingWarn = !t.shop_timings_known
    ? `<span class="badge warning">Shop Timings Unknown</span>`
    : "";

  return `
    <div class="card task-item ${t.is_family_shared ? "family" : ""} ${isCompleted ? "completed" : ""}">
      <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px;">
        <div>
          <strong style="font-size:14.5px;">${escapeHtml(t.title)}</strong>
          <div class="muted">${escapeHtml(t.shop_name)} · Alert at ${t.reminder_distance_m}m</div>
        </div>
        <span class="${badgeClass}">${escapeHtml(badgeLabel)}</span>
      </div>
      <div class="chips">${itemsHtml} ${timingWarn}</div>
      ${t.notes ? `<div class="muted" style="margin-bottom:8px;">${escapeHtml(t.notes)}</div>` : ""}
      <div class="btn-row">
        ${
          !isCompleted
            ? `<button class="btn btn-success btn-sm" onclick="toggleTaskStatus('${t.id}','completed')">Mark Completed</button>`
            : `<button class="btn btn-secondary btn-sm" onclick="toggleTaskStatus('${t.id}','pending')">Reopen</button>`
        }
        <button class="btn btn-danger btn-sm" onclick="deleteTask('${t.id}')">Delete</button>
      </div>
    </div>
  `;
}

function renderHomeDashboard() {
  const myPending = state.tasks.filter((t) => t.assigned_to === state.user.id && t.status === "pending");
  const familyShared = state.tasks.filter((t) => t.is_family_shared);
  const completed = state.tasks.filter((t) => t.status === "completed");

  document.getElementById("home-greeting").textContent = `Hi, ${state.user.name}`;
  document.getElementById("stat-pending").textContent = myPending.length;
  document.getElementById("stat-family").textContent = familyShared.length;
  document.getElementById("stat-completed").textContent = completed.length;
  document.getElementById("stat-alerts").textContent = state.reminders.length;

  const activeRoute = state.routes.find((r) => r.status === "active");
  document.getElementById("home-route-name").textContent = activeRoute ? activeRoute.name : "No active route";

  document.getElementById("home-pending-list").innerHTML = myPending.length
    ? myPending.slice(0, 4).map(renderTaskCard).join("")
    : `<div class="card muted">All tasks completed! Tap + Task to add a reminder.</div>`;

  document.getElementById("home-completed-list").innerHTML = completed.length
    ? completed.slice(0, 2).map(renderTaskCard).join("")
    : `<div class="card muted">No completed tasks yet.</div>`;
}

function renderPersonalTasks() {
  const personal = state.tasks.filter((t) => !t.is_family_shared && t.assigned_to === state.user.id);
  document.getElementById("personal-tasks-list").innerHTML = personal.length
    ? personal.map(renderTaskCard).join("")
    : `<div class="card muted">No personal tasks yet.</div>`;
}

function renderTaskSelects() {
  const shopSel = document.getElementById("task-shop-select");
  shopSel.innerHTML = state.shops
    .map((s) => `<option value="${s.id}">${escapeHtml(s.name)} (${escapeHtml(s.category)})</option>`)
    .join("");

  const assignSel = document.getElementById("task-assign-select");
  const options = [`<option value="${state.user.id}">Myself (${escapeHtml(state.user.name)})</option>`];
  if (state.family && state.family.members) {
    state.family.members
      .filter((m) => m.id !== state.user.id)
      .forEach((m) => {
        options.push(`<option value="${m.id}">${escapeHtml(m.name)} (${escapeHtml(m.family_role)})</option>`);
      });
  }
  assignSel.innerHTML = options.join("");
}

async function handleCreateTask(e) {
  e.preventDefault();
  try {
    const title = document.getElementById("task-title").value.trim();
    const itemsRaw = document.getElementById("task-items").value;
    const items = itemsRaw.split(",").map((x) => x.trim()).filter(Boolean);
    const shop_id = document.getElementById("task-shop-select").value;
    const assigned_to = document.getElementById("task-assign-select").value;
    const reminder_distance_m = parseInt(document.getElementById("task-distance").value, 10) || 300;
    const notes = document.getElementById("task-notes").value.trim();

    await apiFetch("/api/tasks", {
      method: "POST",
      body: JSON.stringify({ title, items, shop_id, assigned_to, reminder_distance_m, notes }),
    });
    e.target.reset();
    document.getElementById("task-distance").value = 300;
    await refreshAllData();
    showToast("Task saved with GPS shop reminder!");
    navigateTo("home");
  } catch (err) {
    showToast(err.message);
  }
}

async function toggleTaskStatus(taskId, newStatus) {
  try {
    await apiFetch(`/api/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify({ status: newStatus }),
    });
    await refreshAllData();
    showToast(newStatus === "completed" ? "Task marked completed!" : "Task reopened.");
  } catch (err) {
    showToast(err.message);
  }
}

async function deleteTask(taskId) {
  try {
    await apiFetch(`/api/tasks/${taskId}`, { method: "DELETE" });
    await refreshAllData();
    showToast("Task deleted.");
  } catch (err) {
    showToast(err.message);
  }
}

function renderFamilyScreen() {
  const card = document.getElementById("family-group-card");
  if (!state.family) {
    card.innerHTML = `
      <span class="badge">Family Sharing</span>
      <h2 style="margin:10px 0 6px;">Create or Join Family Group</h2>
      <div class="form-group">
        <label>Create New Family Group</label>
        <div class="btn-row">
          <input type="text" id="fam-create-name" placeholder="e.g., Sharma Family" style="flex:2;" />
          <button class="btn btn-primary btn-sm" style="flex:1;" onclick="createFamily()">Create</button>
        </div>
      </div>
      <div class="form-group">
        <label>Or Join with Invite Code</label>
        <div class="btn-row">
          <input type="text" id="fam-join-code" placeholder="HOME2026" style="flex:2;" />
          <button class="btn btn-secondary btn-sm" style="flex:1;" onclick="joinFamily()">Join</button>
        </div>
      </div>
    `;
  } else {
    const membersHtml = state.family.members
      .map(
        (m) => `
        <div class="chip">
          ${escapeHtml(m.name)} (${escapeHtml(m.family_role)})
        </div>`
      )
      .join("");
    card.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <span class="badge">Connected Family</span>
        <span class="badge success">Code: ${escapeHtml(state.family.invite_code)}</span>
      </div>
      <h2 style="margin:10px 0 6px;">${escapeHtml(state.family.name)}</h2>
      <p class="muted" style="margin:0 0 8px;">Share the invite code with family members so they can assign errands.</p>
      <div class="chips">${membersHtml}</div>
    `;
  }

  const familyTasks = state.tasks.filter((t) => t.is_family_shared);
  document.getElementById("family-tasks-list").innerHTML = familyTasks.length
    ? familyTasks.map(renderTaskCard).join("")
    : `<div class="card muted">No shared family tasks yet.</div>`;
}

async function createFamily() {
  try {
    const name = document.getElementById("fam-create-name").value.trim();
    if (!name) return;
    await apiFetch("/api/family/create", { method: "POST", body: JSON.stringify({ name }) });
    await refreshAllData();
    showToast("Family group created!");
  } catch (err) {
    showToast(err.message);
  }
}

async function joinFamily() {
  try {
    const invite_code = document.getElementById("fam-join-code").value.trim();
    if (!invite_code) return;
    await apiFetch("/api/family/join", { method: "POST", body: JSON.stringify({ invite_code }) });
    await refreshAllData();
    showToast("Joined family group!");
  } catch (err) {
    showToast(err.message);
  }
}

function initOrRefreshShopMap() {
  if (typeof L === "undefined") return;
  if (!state.shopMap) {
    state.shopMap = L.map("shop-map-container").setView([12.9716, 77.6412], 14);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap",
    }).addTo(state.shopMap);

    state.shopMap.on("click", (e) => {
      const { lat, lng } = e.latlng;
      document.getElementById("shop-lat").value = lat.toFixed(6);
      document.getElementById("shop-lng").value = lng.toFixed(6);
      if (state.shopPickMarker) state.shopPickMarker.setLatLng([lat, lng]);
      else state.shopPickMarker = L.marker([lat, lng]).addTo(state.shopMap);
      showToast(`Selected coordinates: ${lat.toFixed(5)}, ${lng.toFixed(5)}`);
    });
  }
  state.shopMap.invalidateSize();
  state.shops.forEach((s) => {
    L.circleMarker([s.latitude, s.longitude], {
      radius: 8,
      color: "#22d3ee",
      fillColor: "#2563eb",
      fillOpacity: 0.85,
    })
      .addTo(state.shopMap)
      .bindPopup(`<b>${escapeHtml(s.name)}</b><br/>${escapeHtml(s.address)}`);
  });
}

async function handleCreateShop(e) {
  e.preventDefault();
  try {
    const payload = {
      name: document.getElementById("shop-name").value.trim(),
      category: document.getElementById("shop-category").value.trim(),
      address: document.getElementById("shop-address").value.trim(),
      latitude: parseFloat(document.getElementById("shop-lat").value),
      longitude: parseFloat(document.getElementById("shop-lng").value),
      timings_known: document.getElementById("shop-timings-known").checked,
    };
    await apiFetch("/api/shops", { method: "POST", body: JSON.stringify(payload) });
    e.target.reset();
    await refreshAllData();
    showToast("Shop saved! You can now link tasks to it.");
  } catch (err) {
    showToast(err.message);
  }
}

function renderShopsList() {
  const categoryBadge = (cat) => {
    const c = String(cat || "").toLowerCase();
    if (c.includes("grocery")) return "badge success";
    if (c.includes("stationery") || c.includes("book")) return "badge warning";
    if (c.includes("pharmacy") || c.includes("health")) return "badge danger";
    if (c.includes("cafe") || c.includes("bakery")) return "badge indigo";
    return "badge";
  };

  document.getElementById("shops-list").innerHTML = state.shops
    .map((s) => {
      const mon = s.weekly_hours?.monday;
      const hoursLabel = !s.timings_known
        ? "Timings unknown (tap Shop Timings to set)"
        : mon
        ? `Mon: ${mon.open} - ${mon.close}`
        : "Schedule saved";
      return `
      <div class="card">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <strong>${escapeHtml(s.name)}</strong>
          <span class="${categoryBadge(s.category)}">${escapeHtml(s.category)}</span>
        </div>
        <div class="muted">${escapeHtml(s.address)}</div>
        <div class="muted" style="margin:4px 0 8px;">${hoursLabel} · (${s.latitude.toFixed(4)}, ${s.longitude.toFixed(4)})</div>
        <button class="btn btn-secondary btn-sm" onclick="openShopTimings('${s.id}')">Edit Opening/Closing Hours</button>
      </div>`;
    })
    .join("");
}

function openShopTimings(shopId) {
  document.getElementById("timings-shop-select").value = shopId;
  loadShopTimingsForm();
  navigateTo("shop-timings");
}

function renderShopTimingsSelector() {
  const sel = document.getElementById("timings-shop-select");
  const current = sel.value;
  sel.innerHTML = state.shops
    .map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`)
    .join("");
  if (current && state.shops.some((s) => s.id === current)) sel.value = current;
  loadShopTimingsForm();
}

function loadShopTimingsForm() {
  const shopId = document.getElementById("timings-shop-select").value;
  const shop = state.shops.find((s) => s.id === shopId);
  if (!shop) return;

  document.getElementById("timings-known-toggle").checked = shop.timings_known;
  const grid = document.getElementById("timings-days-grid");
  grid.innerHTML = DAYS.map((d) => {
    const cfg = shop.weekly_hours?.[d] || { open: "08:00", close: "21:00", closed: false };
    const isClosed = cfg.closed || (shop.closed_days || []).includes(d);
    return `
      <div class="switch-row">
        <span style="width:86px; text-transform:capitalize; font-size:12.5px;">${d}</span>
        <input type="time" id="open-${d}" value="${cfg.open || "08:00"}" style="padding:5px; font-size:12px;" />
        <input type="time" id="close-${d}" value="${cfg.close || "21:00"}" style="padding:5px; font-size:12px;" />
        <label style="display:flex; align-items:center; gap:4px; font-size:11px;">
          <input type="checkbox" id="closed-${d}" ${isClosed ? "checked" : ""} /> Closed
        </label>
      </div>
    `;
  }).join("");
}

async function saveShopTimings() {
  try {
    const shopId = document.getElementById("timings-shop-select").value;
    const timings_known = document.getElementById("timings-known-toggle").checked;
    const weekly_hours = {};
    const closed_days = [];
    DAYS.forEach((d) => {
      const closed = document.getElementById(`closed-${d}`).checked;
      if (closed) closed_days.push(d);
      weekly_hours[d] = {
        open: document.getElementById(`open-${d}`).value || "08:00",
        close: document.getElementById(`close-${d}`).value || "21:00",
        closed,
      };
    });
    const holidayDate = document.getElementById("timings-holiday-date").value.trim();
    const special_hours = holidayDate
      ? { [holidayDate]: { closed: true, note: "Special Holiday" } }
      : {};

    await apiFetch(`/api/shops/${shopId}/timings`, {
      method: "PUT",
      body: JSON.stringify({ timings_known, weekly_hours, closed_days, special_hours }),
    });
    await refreshAllData();
    showToast("Shop schedule saved!");
  } catch (err) {
    showToast(err.message);
  }
}

function initOrRefreshJourneyMap() {
  if (typeof L === "undefined") return;
  if (!state.journeyMap) {
    state.journeyMap = L.map("journey-map-container").setView([12.9716, 77.6412], 14);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap",
    }).addTo(state.journeyMap);

    state.journeyMap.on("click", (e) => {
      sendJourneyTelemetry(e.latlng.lat, e.latlng.lng, 6.0);
    });
  }
  state.journeyMap.invalidateSize();

  const activeRoute = state.routes.find((r) => r.status === "active");
  if (activeRoute && activeRoute.waypoints.length) {
    const latlngs = activeRoute.waypoints.map((w) => [w.lat, w.lng]);
    if (state.journeyRouteLine) state.journeyMap.removeLayer(state.journeyRouteLine);
    state.journeyRouteLine = L.polyline(latlngs, { color: "#0071e3", weight: 5, opacity: 0.85 }).addTo(state.journeyMap);
    state.journeyMap.fitBounds(state.journeyRouteLine.getBounds(), { padding: [24, 24] });
  }

  state.shops.forEach((s) => {
    L.circle([s.latitude, s.longitude], {
      radius: 300,
      color: "#0071e3",
      fillColor: "#0071e3",
      fillOpacity: 0.1,
      weight: 1,
    })
      .addTo(state.journeyMap)
      .bindTooltip(`${s.name} (300m stop radius)`);
  });

  state.streets.forEach((st) => {
    L.circle([st.center_lat, st.center_lng], {
      radius: st.radius_m || 160,
      color: "#248a3d",
      fillColor: "#34c759",
      fillOpacity: 0.14,
      weight: 1.5,
      dashArray: "4 4",
    })
      .addTo(state.journeyMap)
      .bindTooltip(`Street Zone: ${st.street_name}`);
  });
}

function toggleRealGpsTracking() {
  const btn = document.getElementById("btn-live-gps");
  if (state.isLiveGps) {
    navigator.geolocation.clearWatch(state.gpsWatchId);
    state.isLiveGps = false;
    btn.textContent = "Start Device Live GPS";
    document.getElementById("journey-status-badge").textContent = "Paused";
    return;
  }

  if (!("geolocation" in navigator)) {
    showToast("Browser Geolocation is not supported on this device.");
    return;
  }

  if ("Notification" in window && Notification.permission === "default") {
    Notification.requestPermission().catch(() => {});
  }

  state.isLiveGps = true;
  btn.textContent = "Stop Live GPS";
  document.getElementById("journey-status-badge").textContent = "Live GPS Active";
  document.getElementById("home-journey-badge").textContent = "Live GPS Active";

  state.gpsWatchId = navigator.geolocation.watchPosition(
    (pos) => {
      sendJourneyTelemetry(
        pos.coords.latitude,
        pos.coords.longitude,
        pos.coords.speed || 8.0,
        new Date().toISOString()
      );
    },
    (err) => {
      showToast(`GPS permission/signal issue: ${err.message}`);
    },
    { enableHighAccuracy: true, maximumAge: 5000, timeout: 10000 }
  );
}

async function resetJourneySession() {
  await apiFetch("/api/journey/reset-session", { method: "POST" });
  document.getElementById("journey-status-badge").textContent = "Ready (Reset)";
  document.getElementById("journey-deviation-label").textContent = "Deviation: 0 m";
  showToast("Journey session reset.");
}

async function sendClosedShopTest() {
  // Sets simulated time to 19:25 near Campus Stationery (which closes at 19:00)
  document.getElementById("sim-clock-time").value = "2026-11-30T19:25";
  await sendJourneyTelemetry(12.9768, 77.6372, 7.5);
}

async function runRouteChangeSequence() {
  // Two consecutive off-route pings (~1km east of usual corridor) to trigger real route-change detection
  await sendJourneyTelemetry(12.9740, 77.6510, 9.5);
  await sendJourneyTelemetry(12.9710, 77.6525, 9.5);
}

async function testStreetDiscovery() {
  // Reset cooldown so user can test repeatedly, then ping 100 Feet Road, Indiranagar
  await apiFetch("/api/journey/reset-session", { method: "POST" });
  await sendJourneyTelemetry(12.9739, 77.6392, 5.5);
}

async function sendJourneyTelemetry(lat, lng, speedMps = 8.0, explicitIso = null) {
  try {
    const simClock = document.getElementById("sim-clock-time").value;
    const current_time_iso = explicitIso || (simClock ? `${simClock}:00` : new Date().toISOString());

    const res = await apiFetch("/api/journey/telemetry", {
      method: "POST",
      body: JSON.stringify({ latitude: lat, longitude: lng, speed_mps: speedMps, current_time_iso }),
    });

    if (state.journeyMap) {
      if (state.journeyUserMarker) state.journeyUserMarker.setLatLng([lat, lng]);
      else {
        state.journeyUserMarker = L.circleMarker([lat, lng], {
          radius: 9,
          color: "#ffffff",
          fillColor: "#10b981",
          fillOpacity: 1,
          weight: 2,
        }).addTo(state.journeyMap);
      }
      state.journeyMap.panTo([lat, lng]);
    }

    const devText = res.route_deviation_m !== null ? `${res.route_deviation_m} m` : "--";
    document.getElementById("journey-deviation-label").textContent = `Deviation: ${devText}`;
    const badge = document.getElementById("journey-status-badge");
    badge.className = res.is_off_route ? "badge danger" : "badge success";
    badge.textContent = !res.tracking_enabled
      ? "Tracking Disabled in Privacy"
      : res.is_off_route
      ? `Off Usual Route (streak ${res.off_route_streak})`
      : "On Usual Route";

    document.getElementById("journey-live-telemetry").innerHTML =
      `GPS: (${lat.toFixed(5)}, ${lng.toFixed(5)}) · Pending tasks: ${res.evaluated_tasks_count} · Nearest stop: ${
        res.nearest_pending_shop_distance_m !== null ? `${res.nearest_pending_shop_distance_m} m` : "--"
      }`;

    if (res.street_discoveries && res.street_discoveries.length > 0) {
      handleStreetDiscovery(res.street_discoveries[0]);
    }

    if (res.alerts && res.alerts.length > 0) {
      handleIncomingAiAlerts(res.alerts);
    } else if (!res.tracking_enabled) {
      showToast("Location monitoring is disabled in Privacy Settings.");
    }
  } catch (err) {
    showToast(err.message);
  }
}

function handleIncomingAiAlerts(alerts) {
  const alert = alerts[0];
  state.latestAlert = alert;
  if (alert.reminder_type === "route_changed") {
    state.latestRouteAlert = alert;
    document.getElementById("route-alert-title").textContent = alert.headline;
    document.getElementById("route-alert-body").textContent = alert.spoken_message;
    document.getElementById("route-alert-items").innerHTML = (alert.items || [])
      .map((i) => `<span class="chip">${escapeHtml(i)}</span>`)
      .join("");
  }

  document.getElementById("call-type-badge").textContent = alert.reminder_type.replaceAll("_", " ").toUpperCase();
  document.getElementById("call-headline").textContent = alert.headline;
  document.getElementById("call-shop-subtitle").textContent = `Shop: ${alert.shop_name} (${alert.distance_to_shop_m} m)`;
  document.getElementById("call-spoken-text").textContent = alert.spoken_message;
  document.getElementById("call-items-chips").innerHTML = (alert.items || [])
    .map((i) => `<span class="chip">${escapeHtml(i)}</span>`)
    .join("");

  playRingtoneChime();
  speakText(alert.spoken_message);
  refreshAllData();
  navigateTo("ai-call");
}

function handleStreetDiscovery(discovery) {
  state.activeStreetDiscovery = discovery;
  renderStreetNotificationCard(discovery);
  playRingtoneChime();
  speakText(discovery.spoken_message);

  if ("Notification" in window && Notification.permission === "granted") {
    try {
      new Notification(`You are in ${discovery.street_name}`, {
        body: `Famous for: ${discovery.famous_for}. Tap to select items & shops.`,
      });
    } catch (_) {}
  }
}

function dismissStreetNotification() {
  const card = document.getElementById("street-notification-card");
  if (card) card.classList.add("hidden");
}

function renderStreetPurchases() {
  const purchasesEl = document.getElementById("street-purchases-list");
  if (!purchasesEl) return;
  purchasesEl.innerHTML = state.streetPurchases.length
    ? state.streetPurchases
        .map(
          (p) => `
        <div class="card task-item completed">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong>${escapeHtml(p.shop_name)}</strong>
            <span class="badge success">${escapeHtml(p.status.replaceAll("_", " "))}</span>
          </div>
          <div class="muted">${escapeHtml(p.street_name)}</div>
          <div class="chips">${(p.selected_items || []).map((i) => `<span class="chip">${escapeHtml(i)}</span>`).join("")}</div>
        </div>`
        )
        .join("")
    : `<div class="card muted">No street purchases yet. When GPS detects a street specialty notification, items you buy appear here.</div>`;
}

function renderStreetNotificationCard(discovery) {
  state.activeStreetDiscovery = discovery;
  const card = document.getElementById("street-notification-card");
  if (!card) return;
  card.classList.remove("hidden");

  const itemsHtml = (discovery.recommended_items || [])
    .map(
      (item, idx) => `
      <label class="switch-row" style="cursor:pointer;">
        <div>
          <strong>${escapeHtml(item.name)}</strong>
          <div class="muted">${escapeHtml(item.category || "Specialty")}${item.price_hint ? ` · ${escapeHtml(item.price_hint)}` : ""}</div>
        </div>
        <input type="checkbox" class="street-item-check" value="${escapeHtml(item.name)}" ${idx === 0 ? "checked" : ""} />
      </label>`
    )
    .join("");

  const shops =
    discovery.recommended_shops && discovery.recommended_shops.length
      ? discovery.recommended_shops
      : [
          {
            shop_id: discovery.shop_id,
            shop_name: discovery.shop_name,
            shop_address: discovery.shop_address,
            distance_m: discovery.distance_to_shop_m,
            shop_status: discovery.shop_status || "open",
          },
        ];

  const shopsHtml = shops
    .map(
      (s, idx) => `
      <label class="surface-inset" style="display:flex; align-items:center; justify-content:space-between; gap:10px; cursor:pointer; margin-bottom:8px;">
        <div>
          <strong>${escapeHtml(s.shop_name)}</strong>
          <div class="muted">${escapeHtml(s.shop_address || "")}${s.distance_m != null ? ` · ${s.distance_m} m away` : ""}</div>
        </div>
        <input type="radio" name="street-shop-choice" value="${escapeHtml(s.shop_id)}" ${idx === 0 ? "checked" : ""} style="width:18px; height:18px;" />
      </label>`
    )
    .join("");

  card.innerHTML = `
    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
      <span class="badge success">Location Notification · Street Detected</span>
      <button class="icon-btn" onclick="dismissStreetNotification()">Dismiss</button>
    </div>
    <h2 style="margin:10px 0 4px;">You are on ${escapeHtml(discovery.street_name)}</h2>
    <div class="accent-text" style="margin-bottom:6px;">
      This street is famous for: ${escapeHtml(discovery.famous_for)}
    </div>
    <p class="muted" style="margin:0 0 14px;">${escapeHtml(discovery.spoken_message || discovery.description || "")}</p>

    <div class="bento-two-col bento-equal-col">
      <div>
        <strong style="font-size:13px; display:block; margin-bottom:6px;">1. Select Famous Items to Buy:</strong>
        ${itemsHtml}
        <div class="form-group" style="margin-top:10px;">
          <label>Custom Item (optional)</label>
          <input type="text" id="street-custom-item" placeholder="e.g., Extra Coffee Pack" />
        </div>
      </div>

      <div>
        <strong style="font-size:13px; display:block; margin-bottom:8px;">2. Choose Shop on This Street:</strong>
        ${shopsHtml}
        <div class="btn-row" style="margin-top:12px;">
          <button class="btn btn-primary" style="flex:1;" onclick="buySelectedStreetItems(false)">Buy Selected Items</button>
          <button class="btn btn-success btn-sm" onclick="buySelectedStreetItems(true)">Buy &amp; Add Stop Task</button>
          <button class="btn btn-secondary btn-sm" onclick="speakActiveStreetDiscovery()">Speak</button>
        </div>
      </div>
    </div>
  `;
  card.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function speakActiveStreetDiscovery() {
  if (state.activeStreetDiscovery?.spoken_message) {
    speakText(state.activeStreetDiscovery.spoken_message);
  }
}

async function buySelectedStreetItems(createTask) {
  const d = state.activeStreetDiscovery;
  if (!d) return;
  const checked = Array.from(document.querySelectorAll(".street-item-check:checked")).map((el) => el.value);
  const custom = document.getElementById("street-custom-item")?.value.trim();
  if (custom) checked.push(custom);

  if (!checked.length) {
    showToast("Please select at least one item to buy.");
    return;
  }

  const chosenShopEl = document.querySelector('input[name="street-shop-choice"]:checked');
  const chosenShopId = chosenShopEl ? chosenShopEl.value : d.shop_id;

  try {
    const res = await apiFetch("/api/streets/purchase", {
      method: "POST",
      body: JSON.stringify({
        street_id: d.street_id,
        shop_id: chosenShopId,
        selected_items: checked,
        create_task: createTask,
      }),
    });
    dismissStreetNotification();
    await refreshAllData();
    showToast(
      createTask
        ? `Confirmed & added stop task at ${res.shop_name}!`
        : `Purchased ${res.selected_items.length} item(s) from ${res.shop_name}!`
    );
  } catch (err) {
    showToast(err.message);
  }
}

function playRingtoneChime() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    [523.25, 659.25, 783.99].forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sine";
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(0.08, ctx.currentTime + idx * 0.12);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.12 + 0.25);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(ctx.currentTime + idx * 0.12);
      osc.stop(ctx.currentTime + idx * 0.12 + 0.26);
    });
  } catch (_) {}
}

function speakText(text) {
  if (!state.user?.permission_settings?.voice_calls_enabled) return;
  if ("speechSynthesis" in window) {
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text);
    utter.rate = 0.98;
    utter.pitch = 1.02;
    window.speechSynthesis.speak(utter);
  }
}

function speakLatestCall() {
  const txt = document.getElementById("call-spoken-text").textContent;
  speakText(txt);
}

function speakCurrentRouteAlert() {
  const txt = document.getElementById("route-alert-body").textContent;
  speakText(txt);
}

async function acknowledgeActiveAlert(statusVal, markDone) {
  if (!state.latestAlert) {
    showToast("No active alert to acknowledge.");
    return;
  }
  try {
    await apiFetch(`/api/journey/reminders/${state.latestAlert.reminder_id}/acknowledge`, {
      method: "POST",
      body: JSON.stringify({
        acknowledgement_status: statusVal,
        mark_task_completed: markDone,
      }),
    });
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    await refreshAllData();
    showToast(markDone ? "Task completed via AI Call!" : "Alert safely acknowledged.");
    navigateTo(markDone ? "completion" : "home");
  } catch (err) {
    showToast(err.message);
  }
}

function renderSavedRoutes() {
  document.getElementById("saved-routes-list").innerHTML = state.routes.length
    ? state.routes
        .map(
          (r) => `
      <div style="padding:10px 0; border-bottom:1px solid var(--border-hairline);">
        <strong>${escapeHtml(r.name)}</strong>
        <div class="muted">${escapeHtml(r.start_name)} &rarr; ${escapeHtml(r.end_name)} (${r.waypoints.length} points)</div>
        <span class="badge ${r.status === "active" ? "success" : "indigo"}">${escapeHtml(r.status)}</span>
      </div>`
        )
        .join("")
    : `<div class="muted">No saved routes.</div>`;
}

function renderCompletedTasks() {
  const done = state.tasks.filter((t) => t.status === "completed");
  document.getElementById("completed-tasks-list").innerHTML = done.length
    ? done.map(renderTaskCard).join("")
    : `<div class="card muted">No completed tasks yet.</div>`;
}

async function loadReminders() {
  state.reminders = await apiFetch("/api/journey/reminders");
  renderReminderHistory();
}

function renderReminderHistory() {
  document.getElementById("reminder-history-list").innerHTML = state.reminders.length
    ? state.reminders
        .map((r) => {
          const cardCls =
            r.reminder_type === "route_changed"
              ? "card hist-route"
              : r.reminder_type === "approaching_shop"
              ? "card hist-approach"
              : "card";
          const badgeCls =
            r.reminder_type === "route_changed"
              ? "badge danger"
              : r.reminder_type.includes("closed") || r.reminder_type.includes("closing")
              ? "badge warning"
              : r.reminder_type === "approaching_shop"
              ? "badge"
              : "badge indigo";
          return `
      <div class="${cardCls}">
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <span class="${badgeCls}">${escapeHtml(r.reminder_type.replaceAll("_", " "))}</span>
          <span class="badge success">${escapeHtml(r.acknowledgement_status.replaceAll("_", " "))}</span>
        </div>
        <strong style="display:block; margin-top:8px;">${escapeHtml(r.task_title)} · ${escapeHtml(r.shop_name)}</strong>
        <p class="muted" style="margin:6px 0;">${escapeHtml(r.message)}</p>
        <div class="muted" style="font-size:11px;">Triggered: ${new Date(r.trigger_time).toLocaleString()}</div>
      </div>`;
        })
        .join("")
    : `<div class="card muted">No reminders triggered yet. Start Live GPS Monitor to test!</div>`;
}

function renderSettingsForm() {
  if (!state.user) return;
  const p = state.user.permission_settings;
  document.getElementById("perm-fg-loc").checked = p.foreground_location;
  document.getElementById("perm-bg-loc").checked = p.background_location;
  document.getElementById("perm-share-status").checked = p.share_task_status_with_family;
  document.getElementById("perm-share-loc").checked = p.share_live_location_with_family;
  document.getElementById("perm-voice").checked = p.voice_calls_enabled;
  document.getElementById("perm-safe-driving").checked = p.safe_driving_mode;
}

async function savePermissions() {
  try {
    const payload = {
      foreground_location: document.getElementById("perm-fg-loc").checked,
      background_location: document.getElementById("perm-bg-loc").checked,
      share_task_status_with_family: document.getElementById("perm-share-status").checked,
      share_live_location_with_family: document.getElementById("perm-share-loc").checked,
      voice_calls_enabled: document.getElementById("perm-voice").checked,
      safe_driving_mode: document.getElementById("perm-safe-driving").checked,
      default_reminder_distance_m: state.user?.permission_settings?.default_reminder_distance_m || 300,
    };
    state.user = await apiFetch("/api/auth/permissions", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    showToast("Privacy & safety settings updated.");
  } catch (err) {
    showToast(err.message);
  }
}

function logout() {
  localStorage.removeItem("ai_caller_token");
  state.token = "";
  state.user = null;
  if (state.gpsWatchId) navigator.geolocation.clearWatch(state.gpsWatchId);
  document.getElementById("app-topbar").classList.add("hidden");
  document.getElementById("app-main").classList.add("hidden");
  document.getElementById("app-bottom-nav").classList.add("hidden");
  document.querySelectorAll(".screen").forEach((s) => s.classList.remove("active"));
  document.getElementById("screen-splash").classList.add("active");
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}
