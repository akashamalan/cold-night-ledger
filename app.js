let entries = DATA.ledger;
let weather = {};
let connected = false;
let loading = true;
let hindi = false;
const t = (en, hi) => hindi ? hi : en;
const tr = text => hindi && HI[text] || text;
const district = r => r.district.split(" (")[0];
const dateIST = (date = new Date()) => date.toLocaleDateString("sv-SE", {timeZone:"Asia/Kolkata"});
const targetDay = () => dateIST(new Date(Date.now() + 86400000));
const shortTime = date => date ? new Date(date).toLocaleTimeString("en-GB",
  {timeZone:"Asia/Kolkata", hour:"2-digit", minute:"2-digit"}) + t(" IST"," बजे") : "—";
const formatDate = date => new Date(date + "T12:00:00+05:30").toLocaleDateString(
  t("en-GB","hi-IN"), {timeZone:"Asia/Kolkata", day:"numeric", month:"short", year:"numeric"});
const values = names => Object.fromEntries(names.map(n => [n, tr(n)]));
const forecast = name => weather.target_date === targetDay()
  ? weather.forecasts?.find(f => f.district === name) : null;

function season(date) {
  const [year, month] = date.split("-").map(Number);
  const start = month >= 10 ? year : year - 1;
  return start + "–" + String(start + 1).slice(2);
}
function group(appliance) {
  if (/geyser/i.test(appliance)) return "geyser";
  if (/electric|heater|blower/i.test(appliance)) return "heater";
  if (/coal|angithi|brazier|sigri/i.test(appliance)) return "brazier";
  return "other";
}
function evidence() {
  return {official_suspected:t("Official suspicion","अधिकारी का संदेह"), reported_only:t("Reported only","केवल समाचार में")};
}
function filters() {
  const winters = [...new Set(entries.map(r => season(r.date)))].sort().reverse();
  options($("fSeason"), values(winters), t("All winters","सभी सर्दियाँ"));
  options($("fState"), values(states), t("All states","सभी राज्य"));
  const appliances = {brazier:t("Coal or brazier","कोयला या अंगीठी"), heater:t("Heater or blower","हीटर या ब्लोअर"), geyser:t("Gas geyser","गैस गीज़र")};
  if (entries.some(r => group(r.appliance) === "other")) appliances.other = t("Other","अन्य");
  options($("fApp"), appliances, t("All appliances","सभी उपकरण"));
  options($("fEv"), evidence(), t("All evidence","सभी साक्ष्य"));
  options($("subscribe").elements.state, values(states), t("Choose a state","राज्य चुनें"));
}

const tierName = tier => ({cold:t("Cold","ठंडी"), very_cold:t("Very cold","बहुत ठंडी"), above:t("Above limit","सीमा से ऊपर")})[tier];
const degrees = n => String(n).replace("-","−") + "°C";
function low(row) {
  if (row?.status !== "ok") return t("Unavailable","अनुपलब्ध");
  return `<strong>${degrees(row.low_c)}</strong> <span class="tier ${row.tier}">${tierName(row.tier)}</span>`;
}

const hills = ["Srinagar","Tehri Garhwal","Uttarkashi"];
function zone(title, rows, cold, veryCold, at) {
  rows.sort((a, b) => (a.low_c ?? Infinity) - (b.low_c ?? Infinity));
  const limit = (n, label) => `<span style="--x:${at(n)}"><em>${label}<br>${degrees(n)}</em></span>`;
  return `<div class="zone"><h3>${title}</h3>
    <div class="limits">${limit(veryCold,tierName("very_cold"))}${limit(cold,tierName("cold"))}</div>` +
    rows.map(r => `<button class="row" data-place="${esc(r.district)}"><span class="name">${esc(tr(r.district))}</span>
      <span class="track">${r.status === "ok" ? `<b class="bead ${r.tier}" style="--x:${at(r.low_c)}"></b>` : ""}</span>
      <span class="value">${r.status === "ok" ? `<span class="tier ${r.tier}">${tierName(r.tier)}</span><strong>${degrees(r.low_c)}</strong>`
        : "—"}</span></button>`).join("") + "</div>";
}
function renderWeather() {
  const list = Object.keys(DATA.places).map(name => forecast(name) || {district:name});
  const ready = list.filter(r => r.status === "ok");
  const cold = ready.filter(r => ["very_cold","cold"].includes(r.tier)).length;
  $("cold").textContent = !ready.length && loading ? t("Checking tonight’s forecast…","आज रात का पूर्वानुमान देखा जा रहा है…")
    : !ready.length ? t("Tonight’s forecast is unavailable","आज रात का पूर्वानुमान उपलब्ध नहीं")
    : cold ? t(`${cold} of ${ready.length} districts ${cold === 1 ? "is" : "are"} cold tonight`,`आज रात ${ready.length} में से ${cold} ज़िलों में ठंड`)
    : t("No district is below its cold limit tonight","आज रात कोई ज़िला ठंड की सीमा से नीचे नहीं");
  const lows = ready.map(r => r.low_c);
  const from = Math.min(-2, ...lows) - 1.5, to = Math.max(12, ...lows) + 1.5;
  const at = n => ((n - from) / (to - from) * 100).toFixed(2);
  $("lows").innerHTML =
    zone(t("Hill districts","पहाड़ी ज़िले"), list.filter(r => hills.includes(r.district)), 5, 0, at) +
    zone(t("Plains districts","मैदानी ज़िले"), list.filter(r => !hills.includes(r.district)), 10, 4, at);
  $("status").textContent = [
    t("Forecast fetched ","पूर्वानुमान ") + shortTime(weather.fetched_at),
    ...(base ? [t("last news check ","समाचार जाँच ") + shortTime(weather.last_news)] : []),
    entries.length + t(" reports reviewed"," समीक्षित"),
    ...(base ? [(weather.pending ?? "—") + t(" pending"," लंबित")] : [])
  ].join(", ") + "." + (connected ? "" : t(" Showing the saved ledger."," सहेजा हुआ रिकॉर्ड।"));
  $("emailAlert").hidden = !weather.email_enabled;
  for (const field of $("emailAlert").querySelectorAll("input,button")) field.disabled = !weather.email_enabled;
  renderStateAlert();
}

const map = L.map("map", {scrollWheelZoom:false, zoomSnap:0.1, minZoom:4, maxZoom:12, wheelPxPerZoomLevel:90, maxBounds:[[2,58],[40,104]],
  attributionControl:false, zoomControl:false});
L.control.zoom({position:"topleft"}).addTo(map);
L.control.attribution({prefix:false}).addTo(map);
const nasa = (layer, level, type, options) => L.tileLayer(
  `https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/${layer}/default/GoogleMapsCompatible_Level${level}/{z}/{y}/{x}.${type}`,
  {maxNativeZoom:level, ...options}).addTo(map);
map.createPane("borders").style.zIndex = 450;
map.getPane("borders").style.pointerEvents = "none";
function nasaMap() {
  nasa("ASTER_GDEM_Greyscale_Shaded_Relief", 12, "jpg", {className:"relief",
    attribution:'<a href="https://earthdata.nasa.gov/gibs">NASA EOSDIS GIBS</a>'});
  nasa("Reference_Features", 9, "png", {className:"borders", pane:"borders"});
}
async function mapKeyWorks(key) {
  const size = async query => {
    const response = await fetch(`https://basemaps.cartocdn.com/light_nolabels/6/45/26.png${query}`, {signal:AbortSignal.timeout(6000)});
    if (!response.ok) throw new Error(response.status);
    return (await response.blob()).size;
  };
  try {
    const [plain, keyed] = await Promise.all([size(""), size(`?key=${key}`)]);
    return plain !== keyed;
  } catch { return false; }
}
(async () => {
  const key = encodeURIComponent((window.APP_CONFIG?.MAP_KEY || "").trim());
  if (!key) return nasaMap();
  if (!await mapKeyWorks(key)) {
    console.warn("The map key in config.js was not accepted. Using the NASA map.");
    return nasaMap();
  }
  L.tileLayer(`https://{s}.basemaps.cartocdn.com/light_nolabels/{z}/{x}/{y}{r}.png?key=${key}`, {maxZoom:19, className:"streets",
    attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, © <a href="https://carto.com/attributions">CARTO</a>'}).addTo(map);
})();
const lettering = L.layerGroup().addTo(map);
const layer = L.layerGroup().addTo(map);
const markers = new Map();
let visible = [];
function fit() {
  const records = visible.length ? visible : entries;
  if (records.length) map.fitBounds(records.map(r => [r.lat,r.lng]), {padding:[56,40], maxZoom:8, animate:false});
  else map.setView([28.5,79], 5);
}
function dateText(r) {
  const mark = {day:"", published:"*", approx:"~"}[r.date_precision] || "";
  return mark + formatDate(r.date);
}
function source(r) {
  return `<a href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(tr(r.source))}</a>`;
}
function people(r) {
  return (r.deaths ?? "—") + " " + t(r.deaths === 1 ? "death" : "deaths","मृत्यु") + ", " +
    (r.hospitalised ?? "—") + " " + t("hospitalised","भर्ती");
}
function details(r) {
  return `<h3>${esc(tr(r.district))}, ${esc(tr(r.state))}</h3>
    <div>${dateText(r)}${r.locality ? ", " + esc(tr(r.locality)) : ""}</div>
    <p>${people(r)}<br>${esc(tr(r.appliance))}<br>${evidence()[r.evidence]}</p>
    <p>${esc(tr(r.cause_wording))}</p>${source(r)}`;
}
function pins() {
  const places = new Map();
  for (const r of visible) {
    if (!places.has(district(r))) places.set(district(r), []);
    places.get(district(r)).push(r);
  }
  const list = [];
  for (const [name, reports] of places) {
    const at = map.latLngToLayerPoint([reports[0].lat, reports[0].lng]);
    const near = list.find(pin => pin.at.distanceTo(at) < 30);
    if (near) { near.names.push(name); near.reports.push(...reports); }
    else list.push({at, names:[name], reports});
  }
  return list;
}
const ruler = document.createElement("canvas").getContext("2d");
function placeNames(list) {
  ruler.font = "650 13px DM, 'Nirmala UI', sans-serif";
  const area = map.getSize();
  const taken = list.map(({spot, size}) => [spot.x - size/2 - 2, spot.y - size/2 - 2, spot.x + size/2 + 2, spot.y + size/2 + 2]);
  taken.push([0,0,62,100], [area.x - 62,0,area.x,62]);
  for (const pin of [...list].sort((a,b) => b.deaths - a.deaths)) {
    const {spot, size} = pin, w = ruler.measureText(pin.name).width + 18, h = 24, gap = size/2 + 5;
    const inside = spot.x > 0 && spot.y > 0 && spot.x < area.x && spot.y < area.y;
    const boxes = {right:[spot.x + gap, spot.y - h/2], left:[spot.x - gap - w, spot.y - h/2],
      top:[spot.x - w/2, spot.y - gap - h], bottom:[spot.x - w/2, spot.y + gap]};
    for (const [side,[x,y]] of Object.entries(boxes)) {
      const box = [x, y, x + w, y + h];
      if (inside && (x < 2 || y < 2 || box[2] > area.x - 2 || box[3] > area.y - 2)) continue;
      if (taken.some(o => box[0] < o[2] && box[2] > o[0] && box[1] < o[3] && box[3] > o[1])) continue;
      pin.side = side;
      taken.push(box);
      break;
    }
  }
  return taken;
}
function drawLettering(taken) {
  lettering.clearLayers();
  const area = map.getSize(), zoom = map.getZoom();
  const pinned = new Set(visible.map(district));
  for (const [kind, en, hi, lat, lng] of MAP_NAMES) {
    if (kind === "city" && (zoom < 5.4 || pinned.has(en))) continue;
    if (kind === "state" && zoom < 4.6 || kind === "country" && zoom > 8) continue;
    const size = {country:16, state:13, city:12}[kind];
    ruler.font = `650 ${size}px DM, 'Nirmala UI', sans-serif`;
    const name = t(en, hi), w = ruler.measureText(name).width + 10, h = size + 8;
    const {x, y} = map.latLngToContainerPoint([lat, lng]);
    const box = [x - w/2, y - h/2, x + w/2, y + h/2];
    if (x < -area.x || y < -area.y || x > area.x * 2 || y > area.y * 2) continue;
    if (taken.some(o => box[0] < o[2] && box[2] > o[0] && box[1] < o[3] && box[3] > o[1])) continue;
    taken.push(box);
    L.marker([lat, lng], {interactive:false, keyboard:false, zIndexOffset:-5000,
      icon:L.divIcon({className:"letter " + kind, html:`<span>${esc(name)}</span>`, iconSize:[0,0]})}).addTo(lettering);
  }
}

const landShape = [[68.5,23.5],[70,22],[69.2,21.8],[72.6,20],[73.2,16.5],[74.8,12.8],[76.3,9],[77.5,8],[79.2,10],[80.3,13],[80.3,15.5],
  [82.5,16.7],[86.5,20],[88.8,21.7],[89,24.5],[88.3,26.3],[89.8,26.2],[91.8,25.1],[92.3,23],[93.2,22.2],[94.5,24.5],[97,27.5],[96,29.3],
  [92,27.8],[89,27.9],[88,27.8],[88,26.5],[85,26.7],[81,28.4],[80.2,29],[81,30.3],[79,31.3],[78.7,32.5],[79.5,33],[78.5,35.4],[76.5,35.6],
  [74.2,37],[73.5,36],[74,34],[74.2,32.9],[75.3,32.3],[74.6,31.5],[74,30.5],[73.8,29.9],[72,28],[70,27.8],[69.6,26.8],[71,24.6]];
function inland(x, y) {
  let inside = false, near = 99;
  for (let i = 0, j = landShape.length - 1; i < landShape.length; j = i++) {
    const [ax,ay] = landShape[i], [bx,by] = landShape[j];
    if (ay > y !== by > y && x < (bx - ax) * (y - ay) / (by - ay) + ax) inside = !inside;
    const f = Math.min(1, Math.max(0, ((x-ax)*(bx-ax) + (y-ay)*(by-ay)) / ((bx-ax)**2 + (by-ay)**2)));
    near = Math.min(near, Math.hypot(x - ax - f*(bx-ax), y - ay - f*(by-ay)));
  }
  return inside ? near : -near;
}
const chance = (x,y,n) => {
  let k = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(n, 1274126177);
  k = Math.imul(k ^ k >>> 13, 1274126177);
  return ((k ^ k >>> 16) >>> 0) / 4294967296;
};
function shard(x, y) {
  const cx = Math.floor(x), cy = Math.floor(y);
  let near = 9, next = 9, shade = 0;
  for (let gy = cy - 1; gy <= cy + 1; gy++) for (let gx = cx - 1; gx <= cx + 1; gx++) {
    const d = Math.hypot(gx + chance(gx,gy,1) - x, gy + chance(gx,gy,2) - y);
    if (d < near) { next = near; near = d; shade = chance(gx,gy,3); } else if (d < next) next = d;
  }
  return [next - near, shade];
}
let cold, coldFor, anyCold;
function drawCold() {
  const grid = weather.target_date === targetDay() ? weather.grid : null;
  $("coldSwitch").disabled = !grid;
  const note = () => { if (!anyCold) $("coldNote").textContent = t("No ice tonight. Nowhere in India is forecast to reach 10°C or below.","आज रात बर्फ़ नहीं है। भारत में कहीं भी 10°C या उससे कम का पूर्वानुमान नहीं है।"); };
  $("coldNote").textContent = grid ? t("Approximate. Based on forecasts about 200 km apart.","अनुमानित। लगभग 200 किमी की दूरी पर लिए गए पूर्वानुमानों पर आधारित।") : t("Tonight’s cold is not available yet.","आज रात की ठंड की जानकारी अभी उपलब्ध नहीं है।");
  if (!grid || !$("coldSwitch").checked) { cold?.remove(); return; }
  if (cold && coldFor === weather.fetched_at) { cold.addTo(map); note(); return; }
  cold?.remove();
  coldFor = weather.fetched_at;
  anyCold = false;
  const {north, west, step, rows, cols, lows} = grid;
  const at = (r,c) => lows[Math.min(rows-1, Math.max(0,r)) * cols + Math.min(cols-1, Math.max(0,c))];
  const curve = (a,b,c,d,f) => b + f/2 * (c - a + f * (2*a - 5*b + 4*c - d + f * (3*(b - c) + d - a)));
  const read = (lat,lng) => {
    const y = (north - lat) / step, x = (lng - west) / step, r = Math.floor(y), c = Math.floor(x), f = x - c;
    const line = n => curve(at(n,c-1), at(n,c), at(n,c+1), at(n,c+2), f);
    return curve(line(r-1), line(r), line(r+1), line(r+2), y - r);
  };
  const fixes = (weather.forecasts || []).filter(f => f.status === "ok").map(f => {
    const [, lat, lng] = DATA.places[f.district];
    return [lat, lng, f.low_c - read(lat,lng)];
  });
  const south = north - step * (rows - 1), east = west + step * (cols - 1);
  const mercator = lat => Math.log(Math.tan(Math.PI/4 + lat * Math.PI/360));
  const canvas = document.createElement("canvas");
  const w = canvas.width = 1100, h = canvas.height = 1150, ctx = canvas.getContext("2d"), image = ctx.createImageData(w,h);
  for (let y = 0; y < h; y++) {
    const m = mercator(north) + (mercator(south) - mercator(north)) * (y + .5) / h;
    const lat = (Math.atan(Math.exp(m)) * 2 - Math.PI/2) * 180 / Math.PI;
    if (lat < 18) break;
    for (let x = 0; x < w; x++) {
      const lng = west + (east - west) * (x + .5) / w;
      let low = read(lat,lng);
      if (low > 16) continue;
      const land = Math.min(1, (inland(lng,lat) + .35) / .5);
      if (land <= 0) continue;
      let pull = 0, weight = 0;
      for (const [a,b,gap] of fixes) {
        const near = Math.exp(-((lat-a)**2 + (lng-b)**2) / .5);
        pull += near * gap; weight += near;
      }
      low += pull / Math.max(1, weight);
      const [crack, shade] = shard(x / 30, y / 30), [vein] = shard(x / 11 + 40, y / 11);
      const ice = (10 - low + (shade - .5) * 1.6) / 10;
      if (ice <= 0 || land < shade * .8) continue;
      anyCold = true;
      const thick = Math.min(1, ice);
      const white = Math.max(0, 1 - crack / .07) * .85 + Math.max(0, 1 - vein / .07) * .28 + shade * .22;
      const p = (y * w + x) * 4, mix = (a,b) => { const c = a + (b - a) * thick; return c + (255 - c) * Math.min(1, white); };
      image.data[p] = mix(112,34); image.data[p+1] = mix(184,108); image.data[p+2] = mix(228,190);
      image.data[p+3] = 255 * (.58 + .27 * thick);
    }
  }
  ctx.putImageData(image,0,0);
  cold = L.imageOverlay(canvas.toDataURL(), [[south,west],[north,east]], {className:"ice", interactive:false}).addTo(map);
  note();
}
$("coldSwitch").onchange = drawCold;
let drawn = "";
function drawPins(force) {
  const list = pins();
  for (const pin of list) {
    const {names, reports} = pin;
    pin.deaths = reports.reduce((n,a) => n + (a.deaths || 0),0);
    pin.size = Math.round(24 + 4 * Math.sqrt(pin.deaths));
    pin.spot = map.latLngToContainerPoint([reports[0].lat, reports[0].lng]);
    const state = reports[0].state;
    const whole = visible.every(r => (r.state === state) === names.includes(district(r)));
    pin.name = names.length === 1 ? tr(names[0]) : whole ? tr(state) : `${tr(names[0])} +${names.length - 1}`;
  }
  const taken = placeNames(list);
  drawLettering(taken);
  const key = list.map(pin => pin.names.join() + pin.side).join(";");
  if (!force && key === drawn) return;
  drawn = key;
  layer.clearLayers();
  markers.clear();
  for (const {names, reports, deaths, size, name, side} of list) {
    const hollow = reports.every(r => r.evidence === "reported_only") ? "hollow" : "";
    const label = `${names.map(tr).join(", ")}, ${deaths} ${t(deaths === 1 ? "death" : "deaths","मृत्यु")}`;
    const marker = L.marker([reports[0].lat,reports[0].lng], {alt:label, riseOnHover:true, zIndexOffset:deaths * 10,
      icon:L.divIcon({className:"spot " + hollow, iconSize:[size,size], html:deaths})}).addTo(layer);
    const gap = size / 2;
    if (side) marker.bindTooltip(esc(name), {permanent:true, direction:side, className:"place",
      offset:{left:[-gap,0], right:[gap,0], top:[0,-gap], bottom:[0,gap]}[side]});
    else marker.bindTooltip(esc(name), {direction:"top", offset:[0,-gap], className:"place"});
    marker.bindPopup(`<div class="popup">${reports.map(details).join("<hr>")}</div>
      <div class="popupLow">${names.map(n => `<div>${names.length > 1 ? esc(tr(n)) + ", " : ""}${t("tonight","आज रात")} ${low(forecast(n))}</div>`).join("")}</div>`,
      {minWidth:270, maxWidth:300});
    for (const n of names) markers.set(n, marker);
  }
}
function drawMap() {
  fit();
  drawPins(true);
}
map.on("zoomend", () => drawPins());

const mapBox = map.getContainer();
mapBox.addEventListener("pointermove", event => {
  if (event.movementX || event.movementY) map.scrollWheelZoom.enable();
});
mapBox.addEventListener("pointerdown", () => map.scrollWheelZoom.enable());
mapBox.addEventListener("pointerleave", () => map.scrollWheelZoom.disable());

function drawBars() {
  const tally = key => {
    const sums = new Map();
    for (const r of visible) {
      const row = sums.get(key(r)) || {deaths:0, hurt:0, reports:0};
      row.deaths += r.deaths || 0;
      row.hurt += r.hospitalised || 0;
      row.reports++;
      sums.set(key(r), row);
    }
    return [...sums].sort((a,b) => b[1].deaths - a[1].deaths || b[1].hurt - a[1].hurt);
  };
  const causes = tally(r => group(r.appliance)), places = tally(r => r.state);
  const most = Math.max(1, ...[...causes, ...places].map(([,n]) => n.deaths + n.hurt));
  const names = {brazier:t("Coal or brazier","कोयला या अंगीठी"), heater:t("Heater or blower","हीटर या ब्लोअर"), geyser:t("Gas geyser","गैस गीज़र"), other:t("Other","अन्य")};
  const bars = (rows, filter, name) => rows.map(([key,n]) => {
    const label = `${name(key)}: ${people({deaths:n.deaths, hospitalised:n.hurt})}, ${n.reports} ${t(n.reports === 1 ? "incident" : "incidents","घटनाएँ")}`;
    return `<button class="bar ${filter === "fApp" ? key : ""}" data-filter="${filter}" data-value="${esc(key)}" aria-pressed="${$(filter).value === key}" aria-label="${esc(label)}" title="${esc(label)}">
      <span>${esc(name(key))}</span><span class="fill">${n.deaths ? `<i style="width:${n.deaths / most * 100}%"></i>` : ""}${n.hurt ? `<i class="alive" style="width:${n.hurt / most * 100}%"></i>` : ""}</span>
      <span class="count"><strong>${n.deaths}</strong>${n.hurt ? " + " + n.hurt : ""}</span></button>`;
  }).join("");
  $("causeBars").innerHTML = bars(causes, "fApp", key => names[key]);
  $("stateBars").innerHTML = bars(places, "fState", key => tr(key));
  const all = visible.reduce((n,r) => n + (r.deaths || 0),0);
  const coal = causes.find(([key]) => key === "brazier")?.[1].deaths || 0;
  $("finding").innerHTML = coal ? t(`<mark>${coal} of ${all}</mark> reported deaths involved a coal fire or brazier`,
    `दर्ज ${all} मौतों में से <mark>${coal}</mark> कोयले या अंगीठी से जुड़ी हैं`) : t("What was burning, and where","क्या जल रहा था, और कहाँ");
  $("bars").hidden = !visible.length;
}
$("bars").onclick = event => {
  const bar = event.target.closest("[data-filter]");
  if (!bar) return;
  const {filter, value} = bar.dataset;
  $(filter).value = $(filter).value === value ? "" : value;
  render();
  $("bars").querySelector(`[data-filter="${filter}"][data-value="${value}"]`)?.focus({preventScroll:true});
};

let pickedMonth = "";
function drawMonths(list) {
  const months = ["11","12","01","02"];
  for (const r of list) if (!months.includes(r.date.slice(5,7))) months.push(r.date.slice(5,7));
  const rows = months.map(m => {
    const found = list.filter(r => r.date.slice(5,7) === m);
    return {m, places:[...new Set(found.map(r => tr(district(r))))], deaths:found.reduce((n,r) => n + (r.deaths || 0),0),
      name:new Date(Date.UTC(2026, m - 1, 1)).toLocaleDateString(t("en-GB","hi-IN"),{month:"long", timeZone:"UTC"})};
  });
  const all = rows.reduce((n,r) => n + r.deaths,0), top = rows.reduce((a,b) => b.deaths > a.deaths ? b : a);
  $("monthFinding").innerHTML = all ? t(`<mark>${top.deaths} of ${all}</mark> reported deaths happened in ${top.name}`,
    `दर्ज ${all} मौतों में से <mark>${top.deaths}</mark> ${top.name} में हुईं`) : t("When it happened","कब हुआ");
  $("months").innerHTML = rows.map(({m,name,deaths,places}) => `<button class="month ${all && !pickedMonth && m === top.m ? "most" : ""}" data-month="${m}" aria-pressed="${pickedMonth === m}" ${places.length ? "" : "disabled"}>
    <span class="column"><strong>${deaths}</strong><small>${t(deaths === 1 ? "death" : "deaths","मौतें")}</small><i style="height:${deaths / Math.max(1,top.deaths) * 190}px"></i></span>
    <b>${name}</b><span class="where">${places.length ? esc(places.join(", ")) : t("No reports","कोई रिपोर्ट नहीं")}</span></button>`).join("");
}
$("months").onclick = event => {
  const month = event.target.closest("[data-month]")?.dataset.month;
  if (!month) return;
  pickedMonth = pickedMonth === month ? "" : month;
  render();
  $("months").querySelector(`[data-month="${month}"]`)?.focus({preventScroll:true});
};
function toggle(i) {
  const row = $("rows").querySelector(`[data-row="${i}"]`);
  const open = row.getAttribute("aria-expanded") === "true";
  $("rows").querySelector(".more")?.remove();
  for (const el of $("rows").querySelectorAll("[data-row]")) el.setAttribute("aria-expanded","false");
  if (!open) {
    const r = visible[i];
    row.setAttribute("aria-expanded","true");
    const more = document.createElement("tr");
    more.className = "more";
    more.innerHTML = `<td colspan="7"><div class="report"><div><blockquote>${esc(tr(r.cause_wording))}</blockquote>
      <p>${r.locality ? esc(tr(r.locality)) + t(". ","। ") : ""}${t("Tonight","आज रात")} ${low(forecast(district(r)))}</p></div>
      <button class="quiet" data-place="${esc(district(r))}">${t("Show on map","नक्शे पर देखें")}</button></div></td>`;
    row.after(more);
  }
}

function render() {
  const match = (id,value) => !$(id).value || $(id).value === value;
  const inFilters = entries.filter(r => match("fSeason",season(r.date)) && match("fState",r.state) &&
    match("fApp",group(r.appliance)) && match("fEv",r.evidence)).sort((a,b) => b.date.localeCompare(a.date));
  visible = inFilters.filter(r => !pickedMonth || r.date.slice(5,7) === pickedMonth);
  const sum = field => visible.reduce((n,r) => n + (r[field] || 0),0);
  const plus = field => visible.some(r => r[field] == null) ? "+" : "";
  const deaths = sum("deaths"), hurt = sum("hospitalised"), area = new Set(visible.map(r => r.state)).size;
  $("totals").innerHTML = !visible.length ? t("No reports match these filters","कोई रिपोर्ट नहीं मिली") : t(
    `<mark>${deaths}${plus("deaths")} ${deaths === 1 ? "person" : "people"} reported dead</mark> and ${hurt}${plus("hospitalised")} hospitalised in ${visible.length} incident${visible.length === 1 ? "" : "s"} across ${area} state${area === 1 ? " or union territory" : "s and union territories"}`,
    `${visible.length} घटनाओं में <mark>${deaths}${plus("deaths")} मौतें</mark> और ${hurt}${plus("hospitalised")} लोग अस्पताल में भर्ती, ${area} राज्य और केंद्र शासित प्रदेश`);
  $("rows").innerHTML = visible.map((r,i) => `<tr tabindex="0" data-row="${i}" aria-expanded="false">
    <td>${dateText(r)}</td><td><strong>${esc(tr(r.district))}</strong><small>${esc(tr(r.state))}</small></td>
    <td>${esc(tr(r.appliance))}</td><td class="num" data-label="${t("Deaths","मृत्यु")}">${r.deaths ?? "—"}</td><td class="num" data-label="${t("Hospitalised","भर्ती")}">${r.hospitalised ?? "—"}</td>
    <td class="cause"><b class="dot ${r.evidence==="reported_only"?"hollow":""}"></b>${evidence()[r.evidence]}</td>
    <td>${source(r)}</td></tr>`).join("") ||
    `<tr><td colspan="7">${t("Reset the filters to see all entries.","फ़िल्टर रीसेट करें।")}</td></tr>`;
  drawMonths(inFilters);
  drawBars();
  drawMap();
}
function reset() {
  for (const id of ["fSeason","fState","fApp","fEv"]) $(id).value = "";
  pickedMonth = "";
  render();
}
for (const id of ["fSeason","fState","fApp","fEv"]) $(id).onchange = render;
$("reset").onclick = reset;
$("rows").onclick = event => {
  const row = event.target.closest("[data-row]");
  if (row && !event.target.closest("a")) toggle(row.dataset.row);
};
$("rows").onkeydown = e => {
  if (!e.target.matches("[data-row]") || !["Enter"," "].includes(e.key)) return;
  e.preventDefault();
  toggle(e.target.dataset.row);
};
function expand() {
  const big = $("mapPanel").classList.toggle("expanded");
  document.body.classList.toggle("locked", big);
  $("expand").innerHTML = icon(big ? "close" : "expand");
  $("expand").title = big ? t("Close map","नक्शा बंद करें") : t("Expand map","नक्शा बड़ा करें");
  $("expand").setAttribute("aria-label", $("expand").title);
  map.invalidateSize();
  fit();
}
$("expand").onclick = expand;
document.addEventListener("keydown", e => {
  if (e.key==="Escape" && document.body.classList.contains("locked")) expand();
});
window.addEventListener("resize", () => {map.invalidateSize(); drawMap();});
document.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;
  const place = button.dataset.place;
  if (!place) return;
  if (!markers.has(place)) reset();
  $("mapPanel").scrollIntoView({block:"center"});
  const marker = markers.get(place);
  if (marker) {
    map.setView(marker.getLatLng(), 8, {animate:false});
    markers.get(place).openPopup();
  }
});
$("spoken").innerHTML = DATA.hi.split(" ").map(word => `<span>${esc(word)}</span>`).join(" ");
const words = [...$("spoken").children];
const ends = [];
for (const word of words) ends.push((ends.at(-1) || 0) + word.textContent.length + 1);
const before = text => ends[words.findIndex(word => word.textContent === text) - 1] || 0;
const plain = [[0,0], [1,ends.at(-1)]];
const recorded = [[0,0], [2.48,before("खिड़की")], [4.92,before("कमरा")], [11.82,before("तुरंत")],
  [12.18,before("सभी")], [15.46,before("112")], [17.66,ends.at(-1)]].map(([time,letters]) => [time / 17.66, letters]);
function say(letters) {
  const now = ends.findIndex(end => end > letters);
  words.forEach((word,i) => { word.className = now < 0 || i < now ? "said" : i === now ? "now" : ""; });
}
function follow(clip, points) {
  if (!playing || audio !== clip) return;
  const part = clip.duration ? Math.min(1, clip.currentTime / clip.duration) : 0;
  const n = Math.max(1, points.findIndex(point => point[0] >= part));
  const [a,b] = [points[n-1], points[n]];
  say(a[1] + (part - a[0]) / (b[0] - a[0]) * (b[1] - a[1]));
  requestAnimationFrame(() => follow(clip, points));
}
function renderAdvice() {
  $("advice").innerHTML = (hindi ? DATA.hi.split(/(?<=।)\s/) : DATA.en.split(/(?<=\.)\s/)).map(line => `<p>${esc(line)}</p>`).join("");
}
function renderStateAlert() {
  const state = $("subscribe").elements.state.value, box = $("stateAlert");
  box.hidden = !state;
  if (!state) return;
  const rows = Object.keys(DATA.places).filter(name => DATA.places[name][0] === state)
    .map(forecast).filter(r => r?.status === "ok").sort((a, b) => a.low_c - b.low_c);
  const cold = rows.filter(r => r.tier !== "above"), place = tr(state);
  const lows = (cold.length ? cold : rows).map(r => `${tr(r.district)} ${degrees(r.low_c)}`).join(", ");
  const text = !rows.length && loading ? t("Checking tonight’s forecast…","आज रात का पूर्वानुमान देखा जा रहा है…")
    : !rows.length ? t("Tonight’s forecast is unavailable.","आज रात का पूर्वानुमान उपलब्ध नहीं।")
    : cold.length ? t(`Cold tonight in ${place}: ${lows}.`,`${place} में आज रात ठंड: ${lows}।`)
    : t(`No listed district in ${place} is below its cold limit tonight: ${lows}.`,`${place} का कोई सूचीबद्ध ज़िला आज रात ठंड की सीमा से नीचे नहीं: ${lows}।`);
  box.querySelector("p").textContent = text;
  const body = encodeURIComponent(`${text}\n\n${hindi ? DATA.hi : DATA.en}\n\nhttps://akashamalan.github.io/cold-night-ledger/`);
  const subject = encodeURIComponent(t(`Cold night alert: ${place}`,`ठंडी रात की चेतावनी: ${place}`));
  $("sendWhatsApp").href = "https://wa.me/?text=" + body;
  $("sendEmail").href = matchMedia("(pointer:coarse)").matches ? `mailto:?subject=${subject}&body=${body}`
    : `https://mail.google.com/mail/?view=cm&su=${subject}&body=${body}`;
}
$("subscribe").elements.state.onchange = renderStateAlert;
$("subscribe").onsubmit = async event => {
  event.preventDefault();
  const button = event.target.querySelector("button");
  button.disabled = true;
  try {
    await api("/subscribe", Object.fromEntries(new FormData(event.target)));
    $("sent").textContent = t("Check your inbox to confirm your subscription.","अपने ईमेल में पुष्टि लिंक खोलें।");
    event.target.reset();
  } catch {
    $("sent").textContent = t("Could not request an email. Try again later.","ईमेल नहीं भेज सके। पुनः प्रयास करें।");
  } finally { button.disabled = false; }
};

let playing = false;
let audio;
function finish(message="") {
  playing = false;
  $("spoken").classList.remove("reading");
  $("play").firstElementChild.outerHTML = icon("play");
  $("play").querySelector("span").textContent = t("Play Hindi warning","हिंदी में चेतावनी सुनें");
  $("wStatus").textContent = message;
}
$("play").onclick = async () => {
  if (playing) {
    audio?.pause();
    window.speechSynthesis?.cancel();
    finish();
    return;
  }
  playing = true;
  say(0);
  $("spoken").classList.add("reading");
  $("play").firstElementChild.outerHTML = icon("stop");
  $("play").querySelector("span").textContent = t("Stop warning","रोकें");
  if (window.APP_CONFIG.API_BASE) {
    try {
      $("wStatus").textContent = t("Loading voice…","आवाज़ लोड हो रही है…");
      const result = await api("/warn",{});
      if (!playing) return;
      audio = new Audio("data:audio/mpeg;base64," + result.audio_base64);
      audio.onended = () => finish(t("Amazon Polly","अमेज़न पॉली"));
      await audio.play();
      follow(audio, plain);
      $("wStatus").textContent = t("Amazon Polly","अमेज़न पॉली");
      return;
    } catch {}
  }
  const fallback = () => {
    finish(t("Hindi voice unavailable. Read the safety guide.","हिंदी आवाज़ उपलब्ध नहीं है।"));
    $("safety").scrollIntoView();
  };
  const voice = window.speechSynthesis?.getVoices().find(v => v.lang.startsWith("hi"));
  if (!voice) {
    try {
      audio = new Audio("hindi.mp3");
      audio.onended = () => finish();
      await audio.play();
      follow(audio, recorded);
      $("wStatus").textContent = t("Offline voice · Piper","ऑफ़लाइन आवाज़ · पाइपर");
    } catch { fallback(); }
    return;
  }
  const speech = new SpeechSynthesisUtterance(DATA.hi);
  speech.lang = "hi-IN";
  speech.voice = voice;
  speech.onboundary = event => say(event.charIndex);
  speech.onend = () => finish();
  speech.onerror = () => { if (playing) fallback(); };
  $("wStatus").textContent = t("Browser voice","ब्राउज़र की आवाज़");
  speechSynthesis.speak(speech);
};
window.speechSynthesis?.getVoices();

function updatePage() {
  $("today").textContent = new Date().toLocaleDateString(t("en-GB","hi-IN"),
    {weekday:"long", day:"numeric",month:"long",year:"numeric", timeZone:"Asia/Kolkata"});
  filters();
  renderAdvice();
  renderWeather();
  render();
  drawCold();
}
$("language").onclick = () => {
  hindi = !hindi;
  document.documentElement.lang = t("en","hi");
  $("language").textContent = t("हिन्दी","English");
  document.querySelectorAll("[data-hi]").forEach(element => {
    element.dataset.en ||= element.textContent;
    element.textContent = t(element.dataset.en, element.dataset.hi);
  });
  document.querySelectorAll("[data-hi-label]").forEach(element => {
    element.dataset.enLabel ||= element.getAttribute("aria-label");
    const label = t(element.dataset.enLabel, element.dataset.hiLabel);
    element.setAttribute("aria-label", label);
    if (element.title) element.title = label;
  });
  document.title = t("Cold Night Ledger · Winter safety in India","कोल्ड नाइट लेजर · भारत में सर्दियों की सुरक्षा");
  for (const [end, en, hi] of [["in","Zoom in","ज़ूम बढ़ाएँ"], ["out","Zoom out","ज़ूम घटाएँ"]]) {
    const button = mapBox.querySelector(".leaflet-control-zoom-" + end);
    button.title = t(en,hi);
    button.setAttribute("aria-label", t(en,hi));
  }
  updatePage();
};

const HILLS = ["Tehri Garhwal", "Uttarkashi", "Srinagar"];
const GRID = {north:38, west:66, step:2, rows:16, cols:17};

async function lowsFor(points, date) {
  const query = new URLSearchParams({
    latitude: points.map(p => p[0]).join(), longitude: points.map(p => p[1]).join(),
    daily: "temperature_2m_min", timezone: "Asia/Kolkata", forecast_days: 3
  });
  const response = await fetch("https://api.open-meteo.com/v1/forecast?" + query, {signal:AbortSignal.timeout(20000)});
  if (!response.ok) throw Error("Forecast unavailable.");
  const places = await response.json();
  if (places.length !== points.length) throw Error("Incomplete forecast.");
  return places.map(({daily, daily_units}) => {
    const low = daily.temperature_2m_min[daily.time.indexOf(date)];
    return daily_units.temperature_2m_min === "°C" && Number.isFinite(low) ? low : null;
  });
}

async function directForecast() {
  const date = targetDay();
  try {
    const saved = JSON.parse(localStorage.getItem("forecast"));
    if (saved.target_date === date && Date.now() - new Date(saved.fetched_at) < 3 * 3600000) return saved;
  } catch {}
  const names = Object.keys(DATA.places);
  const points = Array.from({length:GRID.rows * GRID.cols}, (_, i) =>
    [GRID.north - Math.floor(i / GRID.cols) * GRID.step, GRID.west + i % GRID.cols * GRID.step]);
  const ice = lowsFor(points, date).catch(() => [null]);
  const lows = await lowsFor(names.map(name => DATA.places[name].slice(1)), date);
  const result = {
    target_date: date, fetched_at: new Date().toISOString(),
    grid: weather.target_date === date ? weather.grid : null,
    forecasts: names.map((district, i) => {
      const low = lows[i], [veryCold, cold] = HILLS.includes(district) ? [0, 5] : [4, 10];
      return {
        district, state:DATA.places[district][0], target_date:date, low_c:low,
        status: low === null ? "unavailable" : "ok",
        tier: low === null ? "unavailable" : low <= veryCold ? "very_cold" : low <= cold ? "cold" : "above"
      };
    })
  };
  ice.then(grid => {
    if (grid.includes(null) || weather !== result) return;
    result.grid = {...GRID, target_date:date, lows:grid};
    try { localStorage.setItem("forecast", JSON.stringify(result)); } catch {}
    drawCold();
  });
  return result;
}

async function refresh() {
  if (!base) {
    weather = await directForecast().catch(() => ({}));
    loading = false;
    updatePage();
    return;
  }
  const [ledger, night] = await Promise.allSettled([api("/ledger"), api("/tonight")]);
  connected = ledger.status === "fulfilled";
  loading = false;
  entries = connected ? ledger.value : DATA.ledger;
  weather = night.status === "fulfilled" && night.value.target_date === targetDay() ? night.value : {};
  updatePage();
}
updatePage();
refresh();
if (local) {
  for (const delay of [6000, 18000, 35000]) {
    setTimeout(() => {
      if (!weather.fetched_at || !weather.last_news) refresh();
    }, delay);
  }
}
setInterval(() => {
  if (weather.target_date && weather.target_date !== targetDay()) {
    weather = {};
    updatePage();
  }
}, 30000);
setInterval(refresh, 15 * 60 * 1000);
window.addEventListener("pageshow", event => {if (event.persisted) refresh();});


