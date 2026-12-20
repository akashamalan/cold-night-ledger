const key = () => $("key").value;

function fields(form, row = {}) {
  form.append($("fields").content.cloneNode(true));
  const district = form.elements.district;
  const names = Object.keys(DATA.places).sort();
  options(district, Object.fromEntries(names.map(name => [name,name])), "Choose district");
  for (const field of form.elements) field.value = row[field.name] ?? "";
  district.onchange = () => {
    form.elements.state.value = DATA.places[district.value]?.[0] || "";
  };
  district.onchange();
  const controls = document.createElement("div");
  controls.className = "full";
  controls.innerHTML = row.id ? `
    <label class="verified"><input type="checkbox" required name="checked"> I checked the source and ruled out a duplicate.</label>
    <button class="primary" value="approve">Approve and publish</button>
    <button value="reject" formnovalidate>Reject</button>`
    : '<button class="primary">Add to review queue</button>';
  form.append(controls);
  const message = document.createElement("p");
  message.className = "full";
  message.setAttribute("role", "status");
  form.append(message);
  form.onsubmit = async event => {
    event.preventDefault();
    const button = event.submitter;
    const body = Object.fromEntries(new FormData(form));
    body.id = row.id;
    body.action = button.value;
    body.checked = body.checked === "on";
    button.disabled = true;
    try {
      const result = await api(row.id ? "/review" : "/manual", body, key());
      form.reset();
      form.parentElement.open = false;
      await loadQueue(result.message || "Added for review. Open the report below to verify it.");
      window.scrollTo(0,0);
    } catch (error) {
      message.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  };
}

async function loadQueue(message) {
  $("feedback").textContent = "Loading…";
  try {
    const rows = await api("/pending", undefined, key());
    $("workspace").hidden = false;
    $("feedback").textContent = message;
    $("queue").replaceChildren();
    $("pendingCount").textContent = rows.length + " awaiting review";
    rows.sort((a,b) => b.published.localeCompare(a.published));
    for (const row of rows) {
      const item = document.createElement("details");
      item.innerHTML = `<summary>${esc(row.title || row.source + ", " + row.district)}
        <small>${esc(row.published)}</small></summary>
        <p><a target="_blank" rel="noopener noreferrer" href="${esc(row.url)}">Open source article</a>.
        ${row.title ? "Headline suggestions only. Check every field." : "Manually entered. Check every field."}</p>`;
      const form = document.createElement("form");
      fields(form,row);
      item.append(form);
      $("queue").append(item);
    }
  } catch (error) {
    $("workspace").hidden = true;
    $("feedback").textContent = error.message;
  }
}
fields($("manual"));
$("access").onsubmit = event => {
  event.preventDefault();
  loadQueue(local && !window.APP_CONFIG.API_BASE ? "Local preview. Changes stay on this device. No email is sent." : "");
};
$("key").oninput = () => {
  $("workspace").hidden = true;
  $("queue").replaceChildren();
};
