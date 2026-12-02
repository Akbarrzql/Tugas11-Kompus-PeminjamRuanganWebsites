/* UC-01 Registrasi */
(() => {
  if (Auth.getToken()) {
    location.replace("dashboard.html");
    return;
  }

  const form = document.getElementById("register-form");
  const alertBox = document.getElementById("alert");
  const submitBtn = document.getElementById("submit-btn");

  // Validasi di sisi klien (server tetap memvalidasi ulang)
  function validate(v) {
    const errors = {};
    if (v.name.trim().length < 3) errors.name = "Nama lengkap minimal 3 karakter.";
    if (!/^\d{8,15}$/.test(v.nim.trim())) errors.nim = "NIM harus berupa 8-15 digit angka.";
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(v.email.trim())) errors.email = "Format email tidak valid.";
    if (v.password.length < 8) errors.password = "Kata sandi minimal 8 karakter.";
    else if (v.password !== v.password_confirm) errors.password_confirm = "Konfirmasi kata sandi tidak sama.";
    return errors;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    UI.showAlert(alertBox, "");
    const values = UI.formData(form);
    const errors = validate(values);
    if (Object.keys(errors).length) {
      UI.showErrors(form, errors);
      return;
    }
    UI.clearErrors(form);
    UI.setLoading(submitBtn, true, "Mendaftarkan...");
    try {
      await api("/auth/register", { method: "POST", body: values, auth: false });
      location.replace("login.html?registered=1&email=" + encodeURIComponent(values.email.trim().toLowerCase()));
    } catch (err) {
      if (err.errors && Object.keys(err.errors).length) UI.showErrors(form, err.errors);
      UI.showAlert(alertBox, UI.esc(err.message));
      UI.setLoading(submitBtn, false);
    }
  });
})();
