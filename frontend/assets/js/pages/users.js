/* Kelola pengguna (admin) */
(() => {
  if (!Layout.render()) return;
  const me = Auth.getUser() || {};
  const tbody = document.getElementById("users-body");
  const search = document.getElementById("search");
  const roleFilter = document.getElementById("role-filter");

  async function load() {
    try {
      const { users } = await api("/users", { params: { q: search.value.trim(), role: roleFilter.value } });
      if (!users.length) {
        tbody.innerHTML = `<tr><td colspan="5" class="empty">Tidak ada pengguna yang cocok.</td></tr>`;
        return;
      }
      tbody.innerHTML = users
        .map((u) => {
          const self = u.id === me.id;
          const toRole = u.role === "admin" ? "mahasiswa" : "admin";
          return `<tr>
            <td class="name-cell">${UI.esc(u.name)}${self ? ' <span style="color:var(--muted)">(Anda)</span>' : ""}<span class="sub">${UI.esc(u.email)}</span></td>
            <td class="nowrap">${UI.esc(u.nim || "-")}</td>
            <td><span class="badge badge-${u.role}">${u.role === "admin" ? "Admin" : "Mahasiswa"}</span></td>
            <td>${u.total_bookings}</td>
            <td class="actions">${
              self
                ? '<span class="dash">—</span>'
                : `<button class="link-btn link-primary" data-role="${u.id}" data-to="${toRole}" data-name="${UI.esc(u.name)}">
                     Jadikan ${toRole === "admin" ? "Admin" : "Mahasiswa"}</button>
                   <button class="link-btn link-danger" data-delete="${u.id}" data-name="${UI.esc(u.name)}">Hapus</button>`
            }</td>
          </tr>`;
        })
        .join("");
    } catch (err) {
      tbody.innerHTML = `<tr><td colspan="5" class="empty">${UI.esc(err.message)}</td></tr>`;
    }
  }

  tbody.addEventListener("click", async (e) => {
    const roleBtn = e.target.closest("[data-role]");
    const delBtn = e.target.closest("[data-delete]");
    try {
      if (roleBtn) {
        const ok = await UI.confirm({
          title: "Ubah Peran",
          message: `Ubah peran <b>${UI.esc(roleBtn.dataset.name)}</b> menjadi <b>${roleBtn.dataset.to}</b>?`,
          confirmText: "Ubah",
        });
        if (!ok) return;
        const res = await api(`/users/${roleBtn.dataset.role}/role`, { method: "PATCH", body: { role: roleBtn.dataset.to } });
        UI.toast(res.message, "success");
        load();
      } else if (delBtn) {
        const ok = await UI.confirm({
          title: "Hapus Pengguna",
          message: `Hapus akun <b>${UI.esc(delBtn.dataset.name)}</b>? Pemesanan aktifnya akan dibatalkan otomatis. Tindakan ini tidak dapat dibatalkan.`,
          confirmText: "Hapus",
          danger: true,
        });
        if (!ok) return;
        const res = await api(`/users/${delBtn.dataset.delete}`, { method: "DELETE" });
        UI.toast(res.message, "success");
        load();
      }
    } catch (err) {
      UI.toast(err.message, "error", 5000);
    }
  });

  search.addEventListener("input", UI.debounce(load, 300));
  roleFilter.addEventListener("change", load);
  load();
})();
