/*
 * Kerangka halaman aplikasi (sidebar + area konten) dan penjaga login.
 * Setiap halaman aplikasi memakai: <body data-page="..." data-admin-only="true?">
 * dan konten halaman di dalam <main id="page">.
 */
const Layout = (() => {
  const MENU = [
    { key: "dashboard", label: "Beranda", href: "dashboard.html" },
    { key: "rooms", label: "Ruangan", href: "rooms.html" },
    { key: "bookings", label: "Pemesanan", href: "bookings.html" },
    { key: "users", label: "Pengguna", href: "users.html", admin: true },
    { key: "profile", label: "Profil", href: "profile.html" },
  ];

  function requireAuth() {
    if (!Auth.getToken()) {
      const next = encodeURIComponent(location.pathname.split("/").pop() + location.search);
      location.replace("login.html?next=" + next);
      return false;
    }
    return true;
  }

  function render() {
    if (!requireAuth()) return false;
    const body = document.body;
    const user = Auth.getUser() || {};
    if (body.dataset.adminOnly === "true" && user.role !== "admin") {
      location.replace("dashboard.html");
      return false;
    }

    const active = body.dataset.page;
    const page = document.getElementById("page");
    const app = document.createElement("div");
    app.className = "app";
    app.innerHTML = `
      <aside class="sidebar">
        <a class="brand" href="dashboard.html" style="text-decoration:none">Pesan Ruangan</a>
        <nav class="nav" aria-label="Menu utama">
          ${MENU.filter((m) => !m.admin || user.role === "admin")
            .map((m) => `<a href="${m.href}" class="${m.key === active ? "active" : ""}">${m.label}</a>`)
            .join("")}
        </nav>
        <div class="sidebar-footer"><button class="logout-btn" type="button" id="logout-btn">Keluar</button></div>
      </aside>`;
    page.classList.add("main");
    app.appendChild(page);
    body.prepend(app);

    document.getElementById("logout-btn").addEventListener("click", async () => {
      const ok = await UI.confirm({ title: "Keluar", message: "Yakin ingin keluar dari aplikasi?", confirmText: "Keluar", danger: true });
      if (!ok) return;
      Auth.clear();
      location.replace("login.html?logout=1");
    });

    // Sinkronkan data pengguna (nama/peran) dengan server di latar belakang.
    api("/auth/me")
      .then(({ user: fresh }) => {
        const changed = fresh.role !== user.role || fresh.name !== user.name;
        Auth.setUser(fresh);
        if (changed) location.reload();
      })
      .catch(() => {});
    return true;
  }

  return { render, requireAuth };
})();
