"use strict";

// Дашборд ReorderRadar: споживає read-only JSON-ендпоінти того самого origin.
// Без фреймворків і збірки — лише fetch + DOM.

const $ = (id) => document.getElementById(id);

const state = { tenantId: null, managerId: "" };

async function getJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

// --- Завантаження tenant'ів ---
async function loadTenants() {
  const select = $("tenant");
  const tenants = await getJSON("/tenants");
  if (!tenants.length) {
    select.innerHTML = `<option value="">— немає tenant'ів —</option>`;
    return;
  }
  select.innerHTML = tenants
    .map((t) => `<option value="${escapeHtml(t.tenant_id)}">${escapeHtml(t.name)}</option>`)
    .join("");
  state.tenantId = tenants[0].tenant_id;
  select.value = state.tenantId;
}

// --- Завантаження менеджерів обраного tenant (для фільтра) ---
async function loadManagers() {
  const select = $("manager");
  state.managerId = "";
  if (!state.tenantId) {
    select.innerHTML = `<option value="">— усі —</option>`;
    return;
  }
  try {
    const managers = await getJSON(`/tenants/${encodeURIComponent(state.tenantId)}/managers`);
    const options = [`<option value="">Усі менеджери</option>`].concat(
      managers.map((m) => `<option value="${escapeHtml(m.manager_id)}">${escapeHtml(m.name)}</option>`)
    );
    select.innerHTML = options.join("");
    select.value = "";
  } catch (err) {
    // Якщо ендпоінт ще недоступний (старий сервер) — фільтр лишається порожнім,
    // але це не має ламати завантаження решти дашборда.
    select.innerHTML = `<option value="">Усі менеджери</option>`;
    console.warn("Не вдалося завантажити менеджерів:", err.message);
  }
}

// --- KPI ---
function renderStats(stats) {
  $("kpi-contacts").textContent = stats.contacts;
  $("kpi-reordered").textContent = stats.reordered;
  $("kpi-declined").textContent = stats.declined;
  $("kpi-conversion").textContent = `${Math.round((stats.conversion ?? 0) * 100)}%`;
  $("overdue-day").textContent = stats.day ? `· ${stats.day}` : "";
}

// --- Таблиця прострочених ---
function renderOverdue(items) {
  const body = $("overdue-body");
  const empty = $("overdue-empty");
  $("overdue-count").textContent = items.length;
  $("overdue-error").hidden = true;

  if (!items.length) {
    body.innerHTML = "";
    empty.hidden = false;
    return;
  }
  empty.hidden = true;

  body.innerHTML = items
    .map((oc) => {
      const c = oc.customer || {};
      return `<tr>
        <td>
          <div class="cust-name cust-link" data-cid="${escapeHtml(c.customer_id)}" role="button" tabindex="0">${escapeHtml(c.name)}</div>
          ${c.typical_product ? `<div class="muted small">${escapeHtml(c.typical_product)}</div>` : ""}
        </td>
        <td>${c.phone ? escapeHtml(c.phone) : "<span class='muted'>—</span>"}</td>
        <td>${oc.manager_name ? escapeHtml(oc.manager_name) : "<span class='muted'>—</span>"}</td>
        <td class="num">${oc.days_since_last}</td>
        <td class="num"><span class="overdue-pill">+${oc.overdue_by_days}</span></td>
        <td class="num">${Math.round(oc.avg_interval_days)}</td>
        <td><button class="script-btn" data-cid="${escapeHtml(c.customer_id)}" data-name="${escapeHtml(c.name)}">Скрипт дзвінка</button></td>
      </tr>`;
    })
    .join("");
}

// --- Скрипт дзвінка (drawer) ---
function openDrawer(name) {
  $("script-customer").textContent = name || "";
  $("script-body").innerHTML = `<p class="loading">Генеруємо скрипт…</p>`;
  $("script-backdrop").hidden = false;
  $("script-drawer").hidden = false;
}

function closeDrawer() {
  $("script-backdrop").hidden = true;
  $("script-drawer").hidden = true;
}

async function showScript(customerId, name) {
  openDrawer(name);
  try {
    const data = await getJSON(
      `/tenants/${encodeURIComponent(state.tenantId)}/customers/${encodeURIComponent(customerId)}/script`
    );
    $("script-body").innerHTML = `<p>${escapeHtml(data.script)}</p>`;
  } catch (err) {
    $("script-body").innerHTML = `<p class="error">Не вдалося отримати скрипт: ${escapeHtml(err.message)}</p>`;
  }
}

// --- Картка клієнта (drawer) ---
const OUTCOME_LABEL = {
  contacted: "📞 Зв'язався",
  reordered: "✅ Відновив",
  declined: "❌ Відмовив",
};

function openCustomerDrawer() {
  $("customer-title").textContent = "Картка клієнта";
  $("customer-body").innerHTML = `<p class="loading">Завантаження…</p>`;
  $("customer-backdrop").hidden = false;
  $("customer-drawer").hidden = false;
}

function closeCustomerDrawer() {
  $("customer-backdrop").hidden = true;
  $("customer-drawer").hidden = true;
}

function infoRow(label, value) {
  return `<div class="info-row"><span class="info-label">${escapeHtml(label)}</span><span>${value}</span></div>`;
}

function renderCustomer(data) {
  const c = data.customer || {};
  const r = data.reorder || {};
  $("customer-title").textContent = c.name || "Картка клієнта";

  const overdueBadge = r.is_overdue
    ? `<span class="overdue-pill">прострочено +${r.overdue_by_days} дн.</span>`
    : `<span class="ok-pill">у графіку</span>`;

  const info = [
    infoRow("Менеджер", escapeHtml(data.manager_name || "—")),
    infoRow("Телефон", c.phone ? escapeHtml(c.phone) : "—"),
    infoRow("Типовий товар", c.typical_product ? escapeHtml(c.typical_product) : "—"),
    infoRow("Замовлень усього", r.orders_count ?? 0),
    infoRow("Середній цикл", r.avg_interval_days != null ? `${Math.round(r.avg_interval_days)} дн.` : "—"),
    infoRow("Останнє замовлення", r.last_order_date ? `${r.last_order_date} (${r.days_since_last} дн. тому)` : "—"),
    infoRow("Статус", overdueBadge),
    c.notes ? infoRow("Нотатки", escapeHtml(c.notes)) : "",
  ].join("");

  const orderRows = data.orders.length
    ? data.orders
        .map((o) => `<tr><td>${escapeHtml(o.order_date)}</td><td>${o.product ? escapeHtml(o.product) : "—"}</td><td class="num">${o.amount != null && o.amount !== "" ? escapeHtml(o.amount) : "—"}</td></tr>`)
        .join("")
    : `<tr><td colspan="3" class="muted">— замовлень немає —</td></tr>`;

  const outcomeItems = data.outcomes.length
    ? data.outcomes
        .map((o) => `<li><span class="muted">${escapeHtml(o.created_at.slice(0, 10))}</span> — ${OUTCOME_LABEL[o.outcome] || escapeHtml(o.outcome)}${o.note ? ` <span class="muted small">(${escapeHtml(o.note)})</span>` : ""}</li>`)
        .join("")
    : `<li class="muted">— контактів ще не було —</li>`;

  $("customer-body").innerHTML = `
    <section class="card-section">${info}</section>
    <section class="card-section">
      <h4>Історія замовлень</h4>
      <div class="table-wrap">
        <table class="mini-table">
          <thead><tr><th>Дата</th><th>Товар</th><th class="num">Сума</th></tr></thead>
          <tbody>${orderRows}</tbody>
        </table>
      </div>
    </section>
    <section class="card-section">
      <h4>Останні контакти</h4>
      <ul class="outcome-list">${outcomeItems}</ul>
    </section>
    <section class="card-actions">
      <button class="act-btn" data-cid="${escapeHtml(c.customer_id)}" data-outcome="contacted">📞 Зв'язався</button>
      <button class="act-btn good" data-cid="${escapeHtml(c.customer_id)}" data-outcome="reordered">✅ Відновив</button>
      <button class="act-btn bad" data-cid="${escapeHtml(c.customer_id)}" data-outcome="declined">❌ Відмовив</button>
    </section>`;
}

async function recordOutcome(customerId, outcome) {
  try {
    const res = await fetch(
      `/tenants/${encodeURIComponent(state.tenantId)}/customers/${encodeURIComponent(customerId)}/outcome`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ outcome }),
      }
    );
    if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
    await showCustomer(customerId); // оновити картку (статус/історія/замовлення)
    await loadDashboard(); // оновити список прострочених і KPI
  } catch (err) {
    $("customer-body").insertAdjacentHTML(
      "afterbegin",
      `<p class="error">Не вдалося зберегти: ${escapeHtml(err.message)}</p>`
    );
  }
}

async function showCustomer(customerId) {
  openCustomerDrawer();
  try {
    const data = await getJSON(
      `/tenants/${encodeURIComponent(state.tenantId)}/customers/${encodeURIComponent(customerId)}`
    );
    renderCustomer(data);
  } catch (err) {
    $("customer-body").innerHTML = `<p class="error">Не вдалося завантажити картку: ${escapeHtml(err.message)}</p>`;
  }
}

// --- Завантаження даних обраного tenant ---
async function loadDashboard() {
  if (!state.tenantId) return;
  const id = encodeURIComponent(state.tenantId);
  const managerQuery = state.managerId ? `?manager_id=${encodeURIComponent(state.managerId)}` : "";
  try {
    const [overdue, stats] = await Promise.all([
      getJSON(`/tenants/${id}/overdue${managerQuery}`),
      getJSON(`/tenants/${id}/stats`),
    ]);
    renderStats(stats);
    renderOverdue(overdue);
  } catch (err) {
    $("overdue-body").innerHTML = "";
    $("overdue-empty").hidden = true;
    const box = $("overdue-error");
    box.textContent = `Помилка завантаження: ${err.message}`;
    box.hidden = false;
  }
}

// --- Події ---
$("tenant").addEventListener("change", async (e) => {
  state.tenantId = e.target.value;
  await loadManagers();
  loadDashboard();
});

$("manager").addEventListener("change", (e) => {
  state.managerId = e.target.value;
  loadDashboard();
});

$("overdue-body").addEventListener("click", (e) => {
  const btn = e.target.closest(".script-btn");
  if (btn) {
    showScript(btn.dataset.cid, btn.dataset.name);
    return;
  }
  const link = e.target.closest(".cust-link");
  if (link) showCustomer(link.dataset.cid);
});

$("script-close").addEventListener("click", closeDrawer);
$("script-backdrop").addEventListener("click", closeDrawer);
$("customer-close").addEventListener("click", closeCustomerDrawer);
$("customer-backdrop").addEventListener("click", closeCustomerDrawer);
$("customer-body").addEventListener("click", (e) => {
  const btn = e.target.closest(".act-btn");
  if (btn) recordOutcome(btn.dataset.cid, btn.dataset.outcome);
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    closeDrawer();
    closeCustomerDrawer();
  }
});

// --- Старт ---
(async function init() {
  try {
    await loadTenants();
    await loadManagers();
    await loadDashboard();
  } catch (err) {
    const box = $("overdue-error");
    box.textContent = `Не вдалося ініціалізувати дашборд: ${err.message}`;
    box.hidden = false;
  }
})();
