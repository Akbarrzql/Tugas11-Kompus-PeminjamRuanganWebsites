/* UC-04 Cek ketersediaan & UC-05 Pesan ruangan */
(() => {
  if (!Layout.render()) return;
  const form = document.getElementById("booking-form");
  const roomSelect = document.getElementById("room_id");
  const availBox = document.getElementById("availability");
  const alertBox = document.getElementById("alert");
  const submitBtn = document.getElementById("submit-btn");
  const params = new URLSearchParams(location.search);
  let checkSeq = 0;
  let available = null;

  form.date.min = UI.todayISO();
  if (params.get("date")) form.date.value = params.get("date");

  async function loadRooms() {
    try {
      const { rooms } = await api("/rooms");
      roomSelect.innerHTML =
        `<option value="">-- Pilih ruangan --</option>` +
        rooms.map((r) => `<option value="${r.id}">${UI.esc(r.name)} — Kapasitas ${r.capacity}</option>`).join("");
      const pre = params.get("room");
      if (pre && rooms.some((r) => String(r.id) === pre)) roomSelect.value = pre;
      checkAvailability();
    } catch (err) {
      roomSelect.innerHTML = `<option value="">Gagal memuat ruangan</option>`;
      UI.showAlert(alertBox, UI.esc(err.message));
    }
  }

  function setAvailability(type, html) {
    availBox.innerHTML = `<div class="alert alert-${type}" style="margin:0">${html}</div>`;
  }

  async function checkAvailability() {
    const { room_id, date, start_time, end_time } = UI.formData(form);
    available = null;
    if (!room_id || !date || !start_time || !end_time) {
      setAvailability("info", "Pilih ruangan, tanggal, dan jam untuk mengecek ketersediaan.");
      return;
    }
    const seq = ++checkSeq;
    setAvailability("info", "Mengecek ketersediaan jadwal...");
    try {
      const res = await api("/bookings/availability", { params: { room_id, date, start_time, end_time } });
      if (seq !== checkSeq) return; // abaikan respons lama
      available = res.available;
      const list = res.booked.length
        ? `<small>Jadwal terisi pada tanggal ini: ${res.booked
            .map((s) => `${s.start_time}–${s.end_time} (${UI.STATUS_LABEL[s.status]})`)
            .join(", ")}</small>`
        : "";
      setAvailability(res.available ? "success" : "danger", UI.esc(res.message) + list);
    } catch (err) {
      if (seq !== checkSeq) return;
      available = false;
      setAvailability("warning", UI.esc(err.message));
    }
  }

  const debouncedCheck = UI.debounce(checkAvailability, 300);
  ["room_id", "date", "start_time", "end_time"].forEach((name) => {
    form[name].addEventListener("change", debouncedCheck);
    form[name].addEventListener("input", debouncedCheck);
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    UI.showAlert(alertBox, "");
    const values = UI.formData(form);
    const errors = {};
    if (!values.room_id) errors.room_id = "Pilih ruangan terlebih dahulu.";
    if (!values.date) errors.date = "Tanggal wajib diisi.";
    if (!values.start_time) errors.start_time = "Jam mulai wajib diisi.";
    if (!values.end_time) errors.end_time = "Jam selesai wajib diisi.";
    else if (values.start_time && values.end_time <= values.start_time) errors.end_time = "Jam selesai harus setelah jam mulai.";
    if (values.purpose.trim().length < 5) errors.purpose = "Keperluan minimal 5 karakter.";
    if (Object.keys(errors).length) {
      UI.showErrors(form, errors);
      return;
    }
    UI.clearErrors(form);
    if (available === false) {
      UI.showAlert(alertBox, "Jadwal yang dipilih tidak tersedia. Silakan pilih jam atau ruangan lain.");
      return;
    }

    UI.setLoading(submitBtn, true, "Menyimpan...");
    try {
      const res = await api("/bookings", {
        method: "POST",
        body: { ...values, room_id: Number(values.room_id), purpose: values.purpose.trim() },
      });
      sessionStorage.setItem("pr_flash", res.message);
      location.href = "bookings.html";
    } catch (err) {
      if (err.errors && Object.keys(err.errors).length) UI.showErrors(form, err.errors);
      UI.showAlert(alertBox, UI.esc(err.message));
      UI.setLoading(submitBtn, false);
      if (err.status === 409) checkAvailability();
    }
  });

  loadRooms();
})();
