const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"]/g, c =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;"}[c]));
const local = ["127.0.0.1", "localhost"].includes(location.hostname);
const base = window.APP_CONFIG.API_BASE.replace(/\/$/, "") || (local ? "/api" : "");
const states = [...new Set(Object.values(DATA.places).map(p => p[0]))].sort();

async function api(path, body, key) {
  if (!base) throw Error("No API connected.");
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (key) headers["X-Admin-Key"] = key;
  const response = await fetch(base + path, {
    method: body ? "POST" : "GET", headers, body: JSON.stringify(body),
    signal: AbortSignal.timeout(15000)
  });
  const result = await response.json();
  if (!response.ok) throw Error(result.error || "Request failed.");
  return result;
}

function options(select, items, label) {
  const old = select.value;
  select.replaceChildren(new Option(label, ""));
  for (const [value, text] of Object.entries(items)) select.add(new Option(text, value));
  if (Object.hasOwn(items, old)) select.value = old;
}

const paths = {
  play:"M6 4v16l13-8Z", stop:"M5 5h14v14H5Z", close:"M6 6l12 12M18 6 6 18",
  expand:"M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6"
};

function icon(name) {
  const fill = ["play","stop"].includes(name) ? "currentColor" : "none";
  return `<svg class="icon ${name}" viewBox="0 0 24 24" stroke="currentColor" fill="${fill}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name]}"/></svg>`;
}
document.querySelectorAll("[data-icon]").forEach(el => el.outerHTML = icon(el.dataset.icon));
