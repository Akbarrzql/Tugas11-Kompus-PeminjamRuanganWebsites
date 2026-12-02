/* UC-06 Riwayat & batal (mahasiswa), UC-08 Persetujuan pemesanan (admin) */
(() => {
  if (!Layout.render()) return;
  const isAdmin = Auth.isAdmin();
  const tabs = document.getElementById("tabs");
  const thead = document.getElementById("bookings-head");
  const tbody = document.getElementById("bookings-body");
  const cols = isAdmin ? 6 : 5;
  let status = "";

  const flash = sessionStorage.getItem("pr_flash");
  if (flash) {
    sessionStorage.removeItem("pr_flash");
    UI.toast(flash, "success");
  }

  if (isAdmin) {
    document.getElementById("page-title").textContent = "Kelola Pemesanan";
    document.getElementById("page-sub").hidden = false;
    document.title = "Kelola Pemesanan · Pesan Ruangan";
  }
  thead.innerHTML = `<tr>
      <th>Ruangan</th>${isAdmin ? "<th>Peminjam</th>" : ""}<th>Tanggal</th><th>Jam</th><th>Status</th>
      <th class="text-right">Aksi</th></tr>`;

  function actions(b) {
    if (isAdmin && b.status === "menunggu") {
      return `<button class="link-btn link-success" data-approve="${b.id}">Setujui</button>
              <button class="link-btn link-danger" data-reject="${b.id}">Tolak</button>`;
    }
    if (b.status === "menunggu" || b.status === "disetujui") {
      return `<button class="link-btn link-danger" data-cancel="${b.id}">Batal</button>`;
    }
    return `<span class="dash">—</span>`;
  }

  async function load() {
    tbody.innerHTML = `<tr class="loading-row"><td colspan="${cols}">Memuat data...</td></tr>`;
    try {
      const { bookings } = await api("/bookings", { params: { status } });
      if (!bookings.length) {
        tbody.innerHTML = `<tr><td colspan="${cols}" class="empty">Belum ada pemesanan${status ? " dengan status ini" : ""}.</td></tr>`;
        return;
      }
      tbody.innerHTML = bookings
        .map(
          (b) => `<tr>
            <td>${UI.esc(b.room_name)}<span class="sub" title="${UI.esc(b.purpose)}">${UI.esc(b.purpose)}</span></td>
            ${isAdmin ? `<td class="nowrap">${UI.esc(UI.shortName(b.user_name))}</td>` : ""}
            <td class="nowrap">${UI.formatDate(b.date)}</td>
            <td class="nowrap">${b.start_time}–${b.end_time}</td>
            <td>${UI.badge(b.status)}${b.note ? `<span class="sub note" title="${UI.esc(b.note)}">${UI.esc(b.note)}</span>` : ""}</td>
            <td class="actions">${actions(b)}</td>
          </tr>`
        )
        .join("");
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="${cols}" class="empty">${UI.esc(err.message)}</td></tr>`;
    }
  }

  tabs.addEventListener("click", (e) => {
    const tab = e.target.closest(".tab");
    if (!tab) return;
    tabs.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === tab));
    status = tab.dataset.status;
    load();
  });

  tbody.addEventListener("click", async (e) => {
    const btn = e.target.closest("button[data-cancel], button[data-approve], button[data-reject]");
    if (!btn) return;
    try {
      let res;
      if (btn.dataset.cancel) {
        const ok = await UI.confirm({
          title: "Batalkan Pemesanan",
          message: "Yakin ingin membatalkan pemesanan ini? Jadwal akan dilepas untuk pengguna lain.",
          confirmText: "Batalkan",
          danger: true,
        });
        if (!ok) return;
        res = await api(`/bookings/${btn.dataset.cancel}/cancel`, { method: "PATCH" });
      } else if (btn.dataset.approve) {
        btn.disabled = true;
        res = await api(`/bookings/${btn.dataset.approve}/status`, { method: "PATCH", body: { status: "disetujui" } });
      } else {
        const note = await UI.confirm({
          title: "Tolak Pemesanan",
          message: "Pemesanan akan ditolak dan jadwal dilepas.",
          confirmText: "Tolak",
          danger: true,
          input: { label: "Alasan penolakan (opsional)", placeholder: "Contoh: Bentrok dengan jadwal praktikum" },
        });
        if (note === false) return;
        res = await api(`/bookings/${btn.dataset.reject}/status`, { method: "PATCH", body: { status: "ditolak", note } });
      }
      UI.toast(res.message, "success");
      load();
    } catch (err) {
      btn.disabled = false;
      UI.toast(err.message, "error", 5000);
    }
  });

  load();
})();
