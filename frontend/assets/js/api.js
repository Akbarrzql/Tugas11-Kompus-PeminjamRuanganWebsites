/*
 * Klien HTTP untuk berkomunikasi dengan back-end.
 * Semua data dikirim/diterima sebagai JSON melalui fetch() (protokol HTTP),
 * token login dikirim pada header "Authorization: Bearer <token>".
 */
const Auth = (() => {
  const TOKEN_KEY = "pr_token";
  const USER_KEY = "pr_user";

  // "Ingat saya" -> localStorage (bertahan setelah browser ditutup), selain itu sessionStorage.
  function store() {
    return localStorage.getItem(TOKEN_KEY) ? localStorage : sessionStorage;
  }

  return {
    getToken() {
      return localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY);
    },
    getUser() {
      try {
        return JSON.parse(store().getItem(USER_KEY) || "null");
      } catch {
        return null;
      }
    },
    save(token, user, remember) {
      this.clear();
      const s = remember ? localStorage : sessionStorage;
      s.setItem(TOKEN_KEY, token);
      s.setItem(USER_KEY, JSON.stringify(user));
    },
    setToken(token) {
      store().setItem(TOKEN_KEY, token);
    },
    setUser(user) {
      store().setItem(USER_KEY, JSON.stringify(user));
    },
    clear() {
      [localStorage, sessionStorage].forEach((s) => {
        s.removeItem(TOKEN_KEY);
        s.removeItem(USER_KEY);
      });
    },
    isAdmin() {
      const u = this.getUser();
      return !!u && u.role === "admin";
    },
  };
})();

class ApiError extends Error {
  constructor(message, status, errors) {
    super(message);
    this.status = status;
    this.errors = errors || {};
  }
}

async function api(path, { method = "GET", body, params, auth = true } = {}) {
  let url = window.APP_CONFIG.API_BASE_URL + path;
  if (params) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== "") qs.append(k, v);
    });
    const s = qs.toString();
    if (s) url += "?" + s;
  }

  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = Auth.getToken();
  if (auth && token) headers.Authorization = "Bearer " + token;

  let res;
  try {
    res = await fetch(url, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
  } catch (e) {
    throw new ApiError("Tidak dapat terhubung ke server. Pastikan back-end sedang berjalan.", 0);
  }

  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }

  if (res.status === 401 && auth) {
    Auth.clear();
    const next = encodeURIComponent(location.pathname.split("/").pop() + location.search);
    location.replace("login.html?expired=1&next=" + next);
    throw new ApiError((data && data.message) || "Sesi berakhir.", 401);
  }
  if (!res.ok) {
    throw new ApiError((data && data.message) || `Permintaan gagal (HTTP ${res.status}).`, res.status, data && data.errors);
  }
  return data;
}
