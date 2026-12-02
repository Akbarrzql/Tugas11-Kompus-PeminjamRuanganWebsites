/* UC-02 Login */
(() => {
  const params = new URLSearchParams(location.search);
  if (Auth.getToken()) {
    location.replace("dashboard.html");
    return;
  }

  const form = document.getElementById("login-form");
  const alertBox = document.getElementById("alert");
  const submitBtn = document.getElementById("submit-btn");

  if (params.get("registered")) UI.showAlert(alertBox, "Pendaftaran berhasil. Silakan masuk dengan akun baru Anda.", "success");
  else if (params.get("expired")) UI.showAlert(alertBox, "Sesi Anda telah berakhir, silakan masuk kembali.", "warning");
  else if (params.get("logout")) UI.showAlert(alertBox, "Anda telah keluar.", "info");
  if (params.get("email")) form.email.value = params.get("email");

  document.getElementById("forgot-link").addEventListener("click", (e) => {
    e.preventDefault();
    UI.modal({
      title: "Lupa kata sandi?",
      body: `<p style="margin:0;color:var(--muted)">Untuk saat ini reset kata sandi dilakukan oleh admin.
             Hubungi admin pengelola ruangan dengan menyertakan NIM dan email terdaftar Anda.</p>`,
      footer: `<button class="btn btn-primary" data-close>Mengerti</button>`,
    });
  });

  document.querySelectorAll(".demo-accounts [data-email]").forEach((btn) =>
    btn.addEventListener("click", () => {
      form.email.value = btn.dataset.email;
      form.password.value = btn.dataset.pass;
      form.password.focus();
    })
  );

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = form.email.value.trim();
    const password = form.password.value;
    if (!email || !password) {
      UI.showAlert(alertBox, "Email dan kata sandi wajib diisi.");
      return;
    }
    UI.setLoading(submitBtn, true, "Memproses...");
    try {
      const remember = form.remember.checked;
      const res = await api("/auth/login", { method: "POST", body: { email, password, remember }, auth: false });
      Auth.save(res.token, res.user, remember);
      const next = params.get("next");
      location.replace(next && /^[\w-]+\.html/.test(next) ? next : "dashboard.html");
    } catch (err) {
      UI.showAlert(alertBox, UI.esc(err.message));
      UI.setLoading(submitBtn, false);
    }
  });
})();
