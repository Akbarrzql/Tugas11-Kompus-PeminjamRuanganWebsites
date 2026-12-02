/* Beranda: kartu statistik + pemesanan terbaru */
(async () => {
  if (!Layout.render()) return;
  const user = Auth.getUser() || {};
  const isAdmin = user.role === "admin";

  document.getElementById("user-avatar").textContent = UI.initial(user.name);
  document.getElementById("user-name").textContent = (user.name || "").split(" ")[0];
  if (!isAdmin) document.getElementById("recent-title").textContent = "Pemesanan Terbaru Saya";

  const body = document.getElementById("recent-body");
  try {
    const { stats, recent_bookings } = await api("/dashboard");
    document.getElementById("stat-rooms").textContent = stats.rooms_available;
    document.getElementById("stat-rooms-hint").textContent = `dari ${stats.rooms_total} ruangan, saat ini`;
    document.getElementById("stat-active").textContent = stats.active_bookings;
    document.getElementById("stat-active-hint").textContent = isAdmin ? "disetujui & belum selesai" : "pemesanan Anda yang disetujui";
    document.getElementById("stat-pending").textContent = stats.pending_bookings;
    document.getElementById("stat-pending-hint").textContent = isAdmin ? "perlu ditinjau admin" : "pengajuan Anda";

    if (!recent_bookings.length) {
      body.innerHTML = `<tr><td colspan="4" class="empty">Belum ada pemesanan. <a href="rooms.html">Pesan ruangan sekarang</a>.</td></tr>`;
      return;
    }
    body.innerHTML = recent_bookings
      .map(
        (b) => `<tr>
          <td>${UI.esc(b.room_name)}</td>
          <td class="nowrap">${UI.esc(UI.shortName(b.user_name))}</td>
          <td class="nowrap">${UI.formatDate(b.date)}</td>
          <td>${UI.badge(b.status)}</td>
        </tr>`
      )
      .join("");
  } catch (err) {
    body.innerHTML = `<tr><td colspan="4" class="empty">${UI.esc(err.message)}</td></tr>`;
  }
})();
