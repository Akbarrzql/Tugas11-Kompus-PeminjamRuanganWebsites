/* UC-03 Lihat ruangan, UC-07 Kelola ruangan (admin: tambah/ubah/hapus) */
(() => {
  if (!Layout.render()) return;
  const isAdmin = Auth.isAdmin();
  const tbody = document.getElementById("rooms-body");
  const search = document.getElementById("search");
  const buildingFilter = document.getElementById("building-filter");
  const addBtn = document.getElementById("add-room-btn");
  let buildings = [];
  let rooms = [];

  if (isAdmin) addBtn.hidden = false;

  async function loadBuildings() {
    try {
      ({ buildings } = await api("/rooms/buildings"));
      const current = buildingFilter.value;
      buildingFilter.innerHTML =
        `<option value="">Semua Gedung</option>` +
        buildings.map((b) => `<option value="${UI.esc(b)}">${UI.esc(b)}</option>`).join("");
      buildingFilter.value = buildings.includes(current) ? current : "";
    } catch (err) {
      UI.toast(err.message, "error");
    }
  }

  async function loadRooms() {
    try {
      ({ rooms } = await api("/rooms", { params: { q: search.value.trim(), building: buildingFilter.value } }));
      render();
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="4" class="empty">${UI.esc(err.message)}</td></tr>`;
    }
  }

  function render() {
    if (!rooms.length) {
      tbody.innerHTML = `<tr><td colspan="4" class="empty">Tidak ada ruangan yang cocok.</td></tr>`;
      return;
    }
    tbody.innerHTML = rooms
      .map(
        (r) => `<tr>
          <td><button class="name-link" data-detail="${r.id}">${UI.esc(r.name)}</button></td>
          <td class="nowrap">${r.capacity} orang</td>
          <td>${UI.esc(r.location)}</td>
          <td class="actions">
            <a class="link-btn link-secondary" href="booking-form.html?room=${r.id}">Pesan</a>
            ${isAdmin ? `<button class="link-btn link-muted" data-edit="${r.id}">Ubah</button>` : ""}
          </td>
        </tr>`
      )
      .join("");
  }

  tbody.addEventListener("click", (e) => {
    const detail = e.target.closest("[data-detail]");
    const edit = e.target.closest("[data-edit]");
    if (detail) openDetail(Number(detail.dataset.detail));
    if (edit) openForm(rooms.find((r) => r.id === Number(edit.dataset.edit)));
  });

  // ---- detail ruangan ----
  async function openDetail(id) {
    try {
      const { room, schedule } = await api(`/rooms/${id}`);
      const scheduleHtml = schedule.length
        ? `<ul class="schedule-list">${schedule
            .map((s) => `<li><span>${UI.formatDate(s.date)} · ${s.start_time}–${s.end_time}</span>${UI.badge(s.status)}</li>`)
            .join("")}</ul>`
        : `<p style="margin:0;color:var(--muted)">Belum ada jadwal terisi.</p>`;
      UI.modal({
        title: room.name,
        body: `<dl class="detail-list">
                 <dt>Kapasitas</dt><dd>${room.capacity} orang</dd>
                 <dt>Lokasi</dt><dd>${UI.esc(room.location)}</dd>
                 <dt>Fasilitas</dt><dd>${UI.esc(room.facilities || "-")}</dd>
               </dl>
               <div style="font-weight:600;margin-bottom:8px">Jadwal terisi mendatang</div>${scheduleHtml}`,
        footer: `<button class="btn btn-ghost" data-close>Tutup</button>
                 <a class="btn btn-secondary" href="booking-form.html?room=${room.id}">Pesan Ruangan Ini</a>`,
      });
    } catch (err) {
      UI.toast(err.message, "error");
    }
  }

  // ---- form tambah/ubah (admin) ----
  function openForm(room) {
    const editing = !!room;
    const r = room || { name: "", capacity: "", building: "", floor: "", facilities: "" };
    UI.modal({
      title: editing ? "Ubah Ruangan" : "Tambah Ruangan",
      body: `<form id="room-form" novalidate>
          <div class="field"><label for="f-name">Nama Ruangan</label>
            <input class="input" id="f-name" name="name" value="${UI.esc(r.name)}" placeholder="Contoh: Lab TULT 0601" required />
            <div class="field-error"></div></div>
          <div class="row-2">
            <div class="field"><label for="f-capacity">Kapasitas (orang)</label>
              <input class="input" id="f-capacity" name="capacity" type="number" min="1" value="${UI.esc(r.capacity)}" required />
              <div class="field-error"></div></div>
            <div class="field"><label for="f-floor">Lantai <span style="color:var(--muted);font-weight:400">(opsional)</span></label>
              <input class="input" id="f-floor" name="floor" type="number" min="0" value="${UI.esc(r.floor ?? "")}" />
              <div class="field-error"></div></div>
          </div>
          <div class="field"><label for="f-building">Gedung</label>
            <input class="input" id="f-building" name="building" list="building-list" value="${UI.esc(r.building)}" placeholder="Contoh: TULT" required />
            <datalist id="building-list">${buildings.map((b) => `<option value="${UI.esc(b)}">`).join("")}</datalist>
            <div class="field-error"></div></div>
          <div class="field" style="margin-bottom:0"><label for="f-facilities">Fasilitas</label>
            <textarea class="textarea" id="f-facilities" name="facilities" placeholder="Contoh: Proyektor, AC, 40 PC">${UI.esc(r.facilities)}</textarea>
            <div class="field-error"></div></div>
        </form>`,
      footer: `${editing ? `<button class="btn btn-ghost" style="color:var(--danger)" data-delete>Hapus</button><span class="spacer"></span>` : ""}
               <button class="btn btn-ghost" data-close>Batal</button>
               <button class="btn btn-primary" data-save>Simpan</button>`,
      onOpen(el, close) {
        const form = el.querySelector("#room-form");
        const saveBtn = el.querySelector("[data-save]");
        const save = async () => {
          const v = UI.formData(form);
          const payload = { ...v, capacity: Number(v.capacity), floor: v.floor === "" ? null : Number(v.floor) };
          UI.setLoading(saveBtn, true, "Menyimpan...");
          try {
            const res = editing
              ? await api(`/rooms/${room.id}`, { method: "PUT", body: payload })
              : await api("/rooms", { method: "POST", body: payload });
            close();
            UI.toast(res.message, "success");
            await loadBuildings();
            await loadRooms();
          } catch (err) {
            UI.showErrors(form, err.errors);
            if (!err.errors || !Object.keys(err.errors).length) UI.toast(err.message, "error");
            UI.setLoading(saveBtn, false);
          }
        };
        saveBtn.addEventListener("click", save);
        form.addEventListener("submit", (e) => {
          e.preventDefault();
          save();
        });
        const delBtn = el.querySelector("[data-delete]");
        if (delBtn)
          delBtn.addEventListener("click", async () => {
            close();
            const ok = await UI.confirm({
              title: "Hapus Ruangan",
              message: `Hapus <b>${UI.esc(room.name)}</b>? Tindakan ini tidak dapat dibatalkan.`,
              confirmText: "Hapus",
              danger: true,
            });
            if (!ok) return;
            try {
              const res = await api(`/rooms/${room.id}`, { method: "DELETE" });
              UI.toast(res.message, "success");
              await loadBuildings();
              await loadRooms();
            } catch (err) {
              UI.toast(err.message, "error", 5000);
            }
          });
      },
    });
  }

  addBtn.addEventListener("click", () => openForm(null));
  search.addEventListener("input", UI.debounce(loadRooms, 300));
  buildingFilter.addEventListener("change", loadRooms);

  loadBuildings();
  loadRooms();
})();
