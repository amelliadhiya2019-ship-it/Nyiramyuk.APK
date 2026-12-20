/* NyiramYuk Offline IndexedDB + Care Urgency Engine */
const DB_NAME = "nyiramyuk_offline_db";
const DB_VER = 1;
const CARE_DEFS = [
  { type: "Penyiraman", col: "water_days", short: "Siram" },
  { type: "Pemupukan", col: "fert_days", short: "Pupuk" },
  { type: "Repotting", col: "repot_days", short: "Ganti Pot" },
  { type: "Pemangkasan", col: "prune_days", short: "Pangkas" },
];
const URGENCY_RANK = { "Overdue": 0, "Due Today": 1, "Upcoming": 2, "Unscheduled": 3 };

let db = null;
let currentStatusFilter = "all";
let currentDetailId = null;

function openDB() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VER);
    req.onupgradeneeded = (e) => {
      const d = e.target.result;
      if (!d.objectStoreNames.contains("plants")) {
        d.createObjectStore("plants", { keyPath: "id", autoIncrement: true });
      }
      if (!d.objectStoreNames.contains("care_logs")) {
        const cs = d.createObjectStore("care_logs", { keyPath: "id", autoIncrement: true });
        cs.createIndex("plant_id", "plant_id", { unique: false });
      }
      if (!d.objectStoreNames.contains("growth_logs")) {
        const gs = d.createObjectStore("growth_logs", { keyPath: "id", autoIncrement: true });
        gs.createIndex("plant_id", "plant_id", { unique: false });
      }
    };
    req.onsuccess = () => { db = req.result; resolve(db); };
    req.onerror = () => reject(req.error);
  });
}

function getAll(storeName) {
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, "readonly");
    const req = tx.objectStore(storeName).getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
}

function putItem(storeName, item) {
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, "readwrite");
    const req = tx.objectStore(storeName).put(item);
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

function deleteItem(storeName, id) {
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, "readwrite");
    const req = tx.objectStore(storeName).delete(id);
    req.onsuccess = () => resolve();
    req.onerror = () => reject(req.error);
  });
}

function todayISO() {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function addDays(iso, days) {
  const d = new Date(iso + "T00:00:00");
  d.setDate(d.getDate() + days);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function diffDays(targetIso, baseIso) {
  const a = new Date(targetIso + "T00:00:00");
  const b = new Date(baseIso + "T00:00:00");
  return Math.round((a - b) / 86400000);
}

function compressImage(file) {
  return new Promise((resolve) => {
    if (!file) return resolve(null);
    const reader = new FileReader();
    reader.onload = (ev) => {
      const img = new Image();
      img.onload = () => {
        const maxDim = 900;
        let w = img.width, h = img.height;
        if (w > maxDim || h > maxDim) {
          if (w > h) { h = Math.round((h * maxDim) / w); w = maxDim; }
          else { w = Math.round((w * maxDim) / h); h = maxDim; }
        }
        const canvas = document.createElement("canvas");
        canvas.width = w; canvas.height = h;
        canvas.getContext("2d").drawImage(img, 0, 0, w, h);
        resolve(canvas.toDataURL("image/jpeg", 0.78));
      };
      img.src = ev.target.result;
    };
    reader.readAsDataURL(file);
  });
}

function showToast(msg) {
  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 2800);
}

function openModal(id) {
  const el = document.getElementById(id);
  el.hidden = false;
  requestAnimationFrame(() => el.classList.add("is-open"));
}
function closeModal(id) {
  const el = document.getElementById(id);
  el.classList.remove("is-open");
  setTimeout(() => { el.hidden = true; }, 240);
}

function switchView(name) {
  ["schedule", "plants", "detail", "journal"].forEach((v) => {
    document.getElementById("view-" + v).hidden = v !== name;
  });
  document.querySelectorAll(".nav-btn[data-nav]").forEach((b) => {
    b.classList.toggle("is-active", b.dataset.nav === name || (name === "detail" && b.dataset.nav === "plants"));
  });
  if (name === "schedule") renderSchedule();
  if (name === "plants") renderPlants();
  if (name === "journal") renderJournal();
}

function computeSchedules(plants, careLogs) {
  const today = todayISO();
  const latestMap = {};
  careLogs.forEach((l) => {
    const key = `${l.plant_id}_${l.care_type}`;
    if (!latestMap[key] || l.care_date > latestMap[key]) latestMap[key] = l.care_date;
  });

  const items = [];
  const counts = { "Overdue": 0, "Due Today": 0, "Upcoming": 0, "Unscheduled": 0 };

  plants.forEach((p) => {
    CARE_DEFS.forEach((def, idx) => {
      const interval = parseInt(p[def.col], 10);
      const lastDate = latestMap[`${p.id}_${def.type}`] || null;
      let status = "Unscheduled", nextDate = null, label = "Belum dijadwalkan";

      if (interval > 0) {
        const base = lastDate || p.created_date || today;
        nextDate = addDays(base, interval);
        const d = diffDays(nextDate, today);
        if (d < 0) { status = "Overdue"; label = `Telat ${Math.abs(d)} hari`; }
        else if (d === 0) { status = "Due Today"; label = "Hari ini"; }
        else { status = "Upcoming"; label = d === 1 ? "Besok" : `${d} hari lagi`; }
      }
      counts[status]++;
      items.push({
        plant_id: p.id, plant_name: p.name, care_type: def.type, care_order: idx,
        interval, last_date: lastDate, next_date: nextDate, status,
        rank: URGENCY_RANK[status], label
      });
    });
  });

  items.sort((a, b) => a.rank - b.rank || (a.next_date || "9999").localeCompare(b.next_date || "9999") || a.care_order - b.care_order);
  return { items, counts };
}

async function renderSchedule() {
  const [plants, logs] = await Promise.all([getAll("plants"), getAll("care_logs")]);
  const { items, counts } = computeSchedules(plants, logs);

  document.getElementById("st-overdue").textContent = counts["Overdue"];
  document.getElementById("st-today").textContent = counts["Due Today"];
  document.getElementById("st-upcoming").textContent = counts["Upcoming"];
  document.getElementById("st-plants").textContent = plants.length;

  const list = document.getElementById("schedule-list");
  if (!plants.length) {
    list.innerHTML = `<div class="empty"><p>Belum ada tanaman. Ketuk <b>+ Tambah</b> untuk mulai.</p></div>`;
    return;
  }

  const filtered = currentStatusFilter === "all" ? items : items.filter((i) => i.status === currentStatusFilter);
  if (!filtered.length) {
    list.innerHTML = `<div class="empty"><p>Tidak ada jadwal pada filter ini.</p></div>`;
    return;
  }

  list.innerHTML = filtered.map((i) => {
    const cls = i.status === "Overdue" ? "is-overdue" : i.status === "Due Today" ? "is-today" : i.status === "Upcoming" ? "is-upcoming" : "";
    const bCls = i.status === "Overdue" ? "b-overdue" : i.status === "Due Today" ? "b-today" : i.status === "Upcoming" ? "b-upcoming" : "b-unscheduled";
    return `
      <div class="schedule-card ${cls}">
        <div style="min-width:0;flex:1;" onclick="openDetail(${i.plant_id})">
          <div style="font-weight:700;">${esc(i.plant_name)} <span style="font-weight:400;color:var(--muted);">&middot; ${i.care_type}</span></div>
          <div style="margin-top:4px;display:flex;gap:6px;flex-wrap:wrap;align-items:center;font-size:12px;color:var(--muted);">
            <span class="badge ${bCls}">${i.label}</span>
            ${i.next_date ? `<span>Target: ${i.next_date}</span>` : ""}
          </div>
        </div>
        <button class="btn btn-sm ${i.status === 'Overdue' || i.status === 'Due Today' ? 'btn-primary' : 'btn-soft'}" onclick="completeCare(${i.plant_id}, '${i.care_type}')">Selesai</button>
      </div>`;
  }).join("");
}

async function completeCare(plantId, careType) {
  await putItem("care_logs", { plant_id: plantId, care_type: careType, care_date: todayISO() });
  showToast(`${careType} berhasil dicatat!`);
  if (currentDetailId === plantId && !document.getElementById("view-detail").hidden) {
    openDetail(plantId);
  } else {
    renderSchedule();
  }
}

async function renderPlants() {
  const plants = await getAll("plants");
  const q = (document.getElementById("plant-search").value || "").toLowerCase().trim();
  const filtered = plants.filter((p) => !q || p.name.toLowerCase().includes(q) || (p.species || "").toLowerCase().includes(q));
  const grid = document.getElementById("plants-grid");

  if (!filtered.length) {
    grid.innerHTML = `<div class="empty" style="grid-column:1/-1;"><p>Belum ada tanaman ditemukan.</p></div>`;
    return;
  }

  grid.innerHTML = filtered.map((p) => `
    <div class="plant-card" onclick="openDetail(${p.id})">
      <div class="plant-cover">
        ${p.photo ? `<img src="${p.photo}" alt="${esc(p.name)}">` : `<span style="color:var(--primary);font-weight:700;">${esc(p.name[0])}</span>`}
        <span class="badge b-cat" style="position:absolute;top:8px;left:8px;">${esc(p.category)}</span>
      </div>
      <div class="plant-body">
        <div style="font-weight:700;font-size:15.5px;">${esc(p.name)}</div>
        ${p.species ? `<div style="font-size:12px;color:var(--muted);font-style:italic;">${esc(p.species)}</div>` : ""}
        <div style="font-size:12px;color:var(--muted);margin-top:6px;">${esc(p.light_need)}</div>
      </div>
    </div>`).join("");
}

async function openDetail(plantId) {
  currentDetailId = plantId;
  const [plants, careLogs, growthLogs] = await Promise.all([getAll("plants"), getAll("care_logs"), getAll("growth_logs")]);
  const plant = plants.find((p) => p.id === plantId);
  if (!plant) return switchView("plants");

  const { items } = computeSchedules([plant], careLogs.filter((l) => l.plant_id === plantId));
  const pGrowth = growthLogs.filter((g) => g.plant_id === plantId).sort((a, b) => b.log_date.localeCompare(a.log_date));

  const el = document.getElementById("view-detail");
  el.innerHTML = `
    <button class="btn btn-secondary btn-sm" style="margin-bottom:12px;" onclick="switchView('plants')">&larr; Kembali</button>
    <div class="timeline-card" style="margin-bottom:14px;">
      ${plant.photo ? `<img src="${plant.photo}" class="timeline-photo" alt="${esc(plant.name)}">` : ""}
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
        <div>
          <span class="badge b-cat">${esc(plant.category)}</span>
          <h2 style="margin:6px 0 2px;font-size:20px;">${esc(plant.name)}</h2>
          ${plant.species ? `<div style="font-size:12.5px;color:var(--muted);font-style:italic;">${esc(plant.species)}</div>` : ""}
        </div>
        <div style="display:flex;gap:6px;">
          <button class="btn btn-secondary btn-sm" onclick="openPlantModal(${plant.id})">Edit</button>
          <button class="btn btn-danger btn-sm" onclick="removePlant(${plant.id})">Hapus</button>
        </div>
      </div>
      <div class="chip-row">
        <span class="chip">${esc(plant.light_need)}</span>
        <span class="chip">${esc(plant.humidity_need)}</span>
        ${plant.soil_condition ? `<span class="chip">Media: ${esc(plant.soil_condition)}</span>` : ""}
      </div>
      ${plant.notes ? `<p style="margin:4px 0 0;font-size:13px;color:var(--muted);">${esc(plant.notes)}</p>` : ""}
      <button class="btn btn-primary btn-sm" style="margin-top:6px;" onclick="openGrowthModal(${plant.id})">+ Catat Progres &amp; pH/PPM</button>
    </div>

    <h3 style="margin:0 0 8px;font-size:15px;">Jadwal Perawatan</h3>
    <div class="list" style="margin-bottom:16px;">
      ${items.map((i) => `
        <div class="schedule-card">
          <div>
            <div style="font-weight:700;">${i.care_type}</div>
            <div style="font-size:12px;color:var(--muted);">${i.label}${i.next_date ? ` &middot; Target: ${i.next_date}` : ""}</div>
          </div>
          <button class="btn btn-soft btn-sm" onclick="completeCare(${plant.id}, '${i.care_type}')">Selesai</button>
        </div>`).join("")}
    </div>

    <h3 style="margin:0 0 8px;font-size:15px;">Riwayat Pertumbuhan (${pGrowth.length})</h3>
    <div class="list">
      ${pGrowth.length ? pGrowth.map((g) => renderGrowthCard(g, plant.name)).join("") : `<div class="empty">Belum ada log pertumbuhan.</div>`}
    </div>`;
  switchView("detail");
}

function renderGrowthCard(g, plantName) {
  return `
    <div class="timeline-card">
      ${g.photo ? `<img src="${g.photo}" class="timeline-photo" alt="Progres">` : ""}
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong style="color:var(--primary-dark);">${esc(plantName)} &middot; ${g.log_date}</strong>
        <button class="btn btn-danger btn-sm" onclick="removeGrowth(${g.id})">Hapus</button>
      </div>
      ${g.note ? `<p style="margin:0;font-size:13px;">${esc(g.note)}</p>` : ""}
      <div class="chip-row">
        ${g.height_cm ? `<span class="chip">Tinggi: ${g.height_cm} cm</span>` : ""}
        ${g.ph_level ? `<span class="chip">pH: ${g.ph_level}</span>` : ""}
        ${g.ppm_level ? `<span class="chip">PPM: ${g.ppm_level}</span>` : ""}
      </div>
    </div>`;
}

async function openPlantModal(editId = null) {
  document.getElementById("form-plant").reset();
  document.getElementById("p-id").value = "";
  document.getElementById("modal-plant-title").textContent = editId ? "Edit Tanaman" : "Tambah Tanaman";
  if (editId) {
    const plants = await getAll("plants");
    const p = plants.find((x) => x.id === editId);
    if (p) {
      document.getElementById("p-id").value = p.id;
      document.getElementById("p-name").value = p.name;
      document.getElementById("p-species").value = p.species || "";
      document.getElementById("p-category").value = p.category;
      document.getElementById("p-soil").value = p.soil_condition || "";
      document.getElementById("p-light").value = p.light_need;
      document.getElementById("p-humidity").value = p.humidity_need;
      document.getElementById("p-water").value = p.water_days || "";
      document.getElementById("p-fert").value = p.fert_days || "";
      document.getElementById("p-repot").value = p.repot_days || "";
      document.getElementById("p-prune").value = p.prune_days || "";
      document.getElementById("p-notes").value = p.notes || "";
    }
  }
  openModal("modal-plant");
}

async function savePlant(e) {
  e.preventDefault();
  const idVal = document.getElementById("p-id").value;
  const plants = await getAll("plants");
  const existing = idVal ? plants.find((p) => p.id === Number(idVal)) : null;
  const file = document.getElementById("p-photo").files[0];
  const photo = file ? await compressImage(file) : (existing ? existing.photo : null);

  const item = {
    name: document.getElementById("p-name").value.trim(),
    species: document.getElementById("p-species").value.trim(),
    category: document.getElementById("p-category").value,
    soil_condition: document.getElementById("p-soil").value.trim(),
    light_need: document.getElementById("p-light").value,
    humidity_need: document.getElementById("p-humidity").value,
    water_days: parseInt(document.getElementById("p-water").value, 10) || null,
    fert_days: parseInt(document.getElementById("p-fert").value, 10) || null,
    repot_days: parseInt(document.getElementById("p-repot").value, 10) || null,
    prune_days: parseInt(document.getElementById("p-prune").value, 10) || null,
    notes: document.getElementById("p-notes").value.trim(),
    photo,
    created_date: existing ? existing.created_date : todayISO(),
  };
  if (existing) item.id = existing.id;

  const savedId = await putItem("plants", item);
  closeModal("modal-plant");
  showToast(existing ? "Tanaman diperbarui!" : "Tanaman ditambahkan!");
  openDetail(savedId);
}

async function removePlant(id) {
  if (!confirm("Hapus tanaman ini beserta semua lognya?")) return;
  await deleteItem("plants", id);
  const [care, growth] = await Promise.all([getAll("care_logs"), getAll("growth_logs")]);
  for (const c of care.filter((x) => x.plant_id === id)) await deleteItem("care_logs", c.id);
  for (const g of growth.filter((x) => x.plant_id === id)) await deleteItem("growth_logs", g.id);
  showToast("Tanaman dihapus.");
  switchView("plants");
}

async function openGrowthModal(preselectId = null) {
  const plants = await getAll("plants");
  if (!plants.length) return showToast("Tambahkan tanaman terlebih dahulu!");
  document.getElementById("form-growth").reset();
  document.getElementById("g-date").value = todayISO();
  const sel = document.getElementById("g-plant");
  sel.innerHTML = plants.map((p) => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
  if (preselectId) sel.value = String(preselectId);
  openModal("modal-growth");
}

async function saveGrowth(e) {
  e.preventDefault();
  const file = document.getElementById("g-photo").files[0];
  const photo = file ? await compressImage(file) : null;
  const item = {
    plant_id: Number(document.getElementById("g-plant").value),
    log_date: document.getElementById("g-date").value || todayISO(),
    height_cm: document.getElementById("g-height").value || null,
    ph_level: document.getElementById("g-ph").value || null,
    ppm_level: document.getElementById("g-ppm").value || null,
    note: document.getElementById("g-note").value.trim(),
    photo,
  };
  await putItem("growth_logs", item);
  closeModal("modal-growth");
  showToast("Progres pertumbuhan tersimpan!");
  if (!document.getElementById("view-detail").hidden && currentDetailId === item.plant_id) {
    openDetail(item.plant_id);
  } else {
    renderJournal();
  }
}

async function removeGrowth(id) {
  if (!confirm("Hapus log ini?")) return;
  await deleteItem("growth_logs", id);
  showToast("Log dihapus.");
  if (!document.getElementById("view-detail").hidden && currentDetailId) openDetail(currentDetailId);
  else renderJournal();
}

async function renderJournal() {
  const [plants, logs] = await Promise.all([getAll("plants"), getAll("growth_logs")]);
  const sel = document.getElementById("journal-filter-plant");
  const curVal = sel.value;
  sel.innerHTML = `<option value="">Semua Tanaman</option>` + plants.map((p) => `<option value="${p.id}">${esc(p.name)}</option>`).join("");
  sel.value = curVal;

  const onlyHydro = document.getElementById("journal-only-hydro").checked;
  const pMap = Object.fromEntries(plants.map((p) => [p.id, p.name]));

  let filtered = logs.sort((a, b) => b.log_date.localeCompare(a.log_date));
  if (curVal) filtered = filtered.filter((l) => l.plant_id === Number(curVal));
  if (onlyHydro) filtered = filtered.filter((l) => l.ph_level || l.ppm_level);

  const list = document.getElementById("journal-list");
  list.innerHTML = filtered.length
    ? filtered.map((g) => renderGrowthCard(g, pMap[g.plant_id] || "Tanaman")).join("")
    : `<div class="empty">Belum ada catatan pertumbuhan.</div>`;
}

function esc(str) {
  return String(str || "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
}

document.getElementById("schedule-filters").addEventListener("click", (e) => {
  if (!e.target.classList.contains("pill")) return;
  currentStatusFilter = e.target.dataset.status;
  document.querySelectorAll("#schedule-filters .pill").forEach((b) => b.classList.toggle("is-active", b === e.target));
  renderSchedule();
});

openDB().then(() => renderSchedule());
