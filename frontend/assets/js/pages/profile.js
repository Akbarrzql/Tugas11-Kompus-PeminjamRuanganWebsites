/* Profil: ubah data diri & kata sandi */
(() => {
  if (!Layout.render()) return;
  const profileForm = document.getElementById("profile-form");
  const passwordForm = document.getElementById("password-form");
  const profileBtn = document.getElementById("profile-btn");
  const passwordBtn = document.getElementById("password-btn");

  function fill(user) {
    document.getElementById("profile-avatar").textContent = UI.initial(user.name);
    document.getElementById("profile-name").textContent = user.name;
    document.getElementById("profile-meta").textContent =
      `${user.role === "admin" ? "Admin" : "Mahasiswa"} · bergabung ${UI.formatDate(user.created_at)}`;
    profileForm.name.value = user.name;
    profileForm.nim.value = user.nim || "";
    profileForm.email.value = user.email;
  }

  fill(Auth.getUser() || {});
  api("/auth/me").then(({ user }) => fill(user)).catch((err) => UI.toast(err.message, "error"));

  profileForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    UI.clearErrors(profileForm);
    UI.setLoading(profileBtn, true, "Menyimpan...");
    try {
      const res = await api("/auth/me", { method: "PUT", body: UI.formData(profileForm) });
      Auth.setUser(res.user);
      fill(res.user);
      UI.toast(res.message, "success");
    } catch (err) {
      UI.showErrors(profileForm, err.errors);
      UI.toast(err.message, "error");
    } finally {
      UI.setLoading(profileBtn, false);
    }
  });

  passwordForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const v = UI.formData(passwordForm);
    const errors = {};
    if (!v.current_password) errors.current_password = "Kata sandi lama wajib diisi.";
    if (v.password.length < 8) errors.password = "Kata sandi minimal 8 karakter.";
    else if (v.password !== v.password_confirm) errors.password_confirm = "Konfirmasi kata sandi tidak sama.";
    if (Object.keys(errors).length) {
      UI.showErrors(passwordForm, errors);
      return;
    }
    UI.clearErrors(passwordForm);
    UI.setLoading(passwordBtn, true, "Menyimpan...");
    try {
      const res = await api("/auth/me/password", { method: "PUT", body: v });
      Auth.setToken(res.token); // token lama tidak berlaku lagi
      passwordForm.reset();
      UI.toast(res.message, "success");
    } catch (err) {
      UI.showErrors(passwordForm, err.errors);
      UI.toast(err.message, "error");
    } finally {
      UI.setLoading(passwordBtn, false);
    }
  });
})();
