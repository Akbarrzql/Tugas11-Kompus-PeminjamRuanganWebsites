/* Komponen UI yang dapat dipakai ulang: toast, modal, badge, format tanggal, form helper. */
const UI = (() => {
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"];
  const STATUS_LABEL = {
    menunggu: "Menunggu",
    disetujui: "Disetujui",
    ditolak: "Ditolak",
    selesai: "Selesai",
    dibatalkan: "Dibatalkan",
  };

  function esc(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatDate(iso) {
    if (!iso) return "-";
    const [y, m, d] = iso.slice(0, 10).split("-");
    return `${d} ${MONTHS[Number(m) - 1]} ${y}`;
  }

  function todayISO() {
    const d = new Date();
    d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
    return d.toISOString().slice(0, 10);
  }

  // "Pangeran Clevario Decaesario" -> "Pangeran C."
  function shortName(name) {
    const parts = String(name || "").trim().split(/\s+/);
    return parts.length > 1 ? `${parts[0]} ${parts[1][0]}.` : parts[0] || "-";
  }

  function initial(name) {
    return (String(name || "?").trim()[0] || "?").toUpperCase();
  }

  function badge(status) {
    return `<span class="badge badge-${esc(status)}">${esc(STATUS_LABEL[status] || status)}</span>`;
  }

  // ---- toast ----
  function toast(message, type = "info", timeout = 3500) {
    let stack = document.querySelector(".toast-stack");
    if (!stack) {
      stack = document.createElement("div");
      stack.className = "toast-stack";
      stack.setAttribute("role", "status");
      stack.setAttribute("aria-live", "polite");
      document.body.appendChild(stack);
    }
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = message;
    stack.appendChild(el);
    setTimeout(() => {
      el.classList.add("hide");
      setTimeout(() => el.remove(), 300);
    }, timeout);
  }

  // ---- modal ----
  function modal({ title, body, footer = "", onOpen, size }) {
    const backdrop = document.createElement("div");
    backdrop.className = "modal-backdrop";
    backdrop.innerHTML = `
      <div class="modal" role="dialog" aria-modal="true" aria-label="${esc(title)}" ${size ? `style="max-width:${size}px"` : ""}>
        <div class="modal-header"><h3>${esc(title)}</h3><button class="modal-close" aria-label="Tutup">&times;</button></div>
        <div class="modal-body">${body}</div>
        ${footer ? `<div class="modal-footer">${footer}</div>` : ""}
      </div>`;
    const close = () => {
      backdrop.remove();
      document.removeEventListener("keydown", onKey);
    };
    const onKey = (e) => e.key === "Escape" && close();
    backdrop.addEventListener("mousedown", (e) => e.target === backdrop && close());
    backdrop.querySelector(".modal-close").addEventListener("click", close);
    backdrop.querySelectorAll("[data-close]").forEach((b) => b.addEventListener("click", close));
    document.addEventListener("keydown", onKey);
    document.body.appendChild(backdrop);
    const el = backdrop.querySelector(".modal");
    const first = el.querySelector("input, select, textarea");
    (first || el.querySelector(".modal-close")).focus();
    if (onOpen) onOpen(el, close);
    return { el, close };
  }

  function confirm({ title, message, confirmText = "Ya", danger = false, input = null }) {
    return new Promise((resolve) => {
      let done = false;
      const inputHtml = input
        ? `<div class="field" style="margin:16px 0 0"><label for="confirm-input">${esc(input.label)}</label>
             <textarea id="confirm-input" class="textarea" placeholder="${esc(input.placeholder || "")}"></textarea></div>`
        : "";
      const { el, close } = modal({
        title,
        body: `<p style="margin:0;color:var(--muted)">${message}</p>${inputHtml}`,
        footer: `<button class="btn btn-ghost" data-close>Batal</button>
                 <button class="btn ${danger ? "btn-danger" : "btn-primary"}" data-ok>${esc(confirmText)}</button>`,
      });
      el.querySelector("[data-ok]").addEventListener("click", () => {
        done = true;
        const value = input ? el.querySelector("#confirm-input").value.trim() : true;
        close();
        resolve(value);
      });
      // resolve(false) saat modal ditutup tanpa konfirmasi
      const observer = new MutationObserver(() => {
        if (!document.body.contains(el)) {
          observer.disconnect();
          if (!done) resolve(false);
        }
      });
      observer.observe(document.body, { childList: true });
    });
  }

  // ---- form helpers ----
  function clearErrors(form) {
    form.querySelectorAll(".field.has-error").forEach((f) => f.classList.remove("has-error"));
    form.querySelectorAll(".field-error").forEach((e) => (e.textContent = ""));
  }

  function showErrors(form, errors) {
    clearErrors(form);
    Object.entries(errors || {}).forEach(([name, msg]) => {
      const input = form.querySelector(`[name="${name}"]`);
      if (!input) return;
      const field = input.closest(".field");
      field.classList.add("has-error");
      let holder = field.querySelector(".field-error");
      if (!holder) {
        holder = document.createElement("div");
        holder.className = "field-error";
        field.appendChild(holder);
      }
      holder.textContent = msg;
    });
    const first = form.querySelector(".has-error input, .has-error select, .has-error textarea");
    if (first) first.focus();
  }

  function formData(form) {
    return Object.fromEntries(new FormData(form).entries());
  }

  function setLoading(button, loading, text) {
    if (loading) {
      button.dataset.label = button.innerHTML;
      button.disabled = true;
      button.innerHTML = `<span class="spinner"></span>${esc(text || "Memproses...")}`;
    } else {
      button.disabled = false;
      if (button.dataset.label) button.innerHTML = button.dataset.label;
    }
  }

  function showAlert(container, message, type = "danger") {
    container.innerHTML = message ? `<div class="alert alert-${type}">${message}</div>` : "";
  }

  function debounce(fn, wait = 300) {
    let t;
    return (...args) => {
      clearTimeout(t);
      t = setTimeout(() => fn(...args), wait);
    };
  }

  return {
    esc, formatDate, todayISO, shortName, initial, badge, toast, modal, confirm,
    clearErrors, showErrors, formData, setLoading, showAlert, debounce, STATUS_LABEL,
  };
})();
