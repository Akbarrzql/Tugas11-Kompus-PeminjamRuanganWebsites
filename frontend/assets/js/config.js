/*
 * Konfigurasi alamat back-end (REST API via HTTP).
 *
 * - Pengembangan lokal: front-end dibuka di http://localhost:5500 (atau port lain),
 *   back-end Flask berjalan di http://localhost:5001 -> dipanggil langsung (CORS).
 * - Produksi (EC2 + Nginx, port 80): Nginx meneruskan /api ke back-end
 *   (reverse proxy), sehingga cukup memakai path relatif "/api".
 *
 * Bisa juga ditimpa manual, misal: API_BASE_URL: "http://10.0.2.15:5001/api"
 */
(function () {
  var host = location.hostname;
  var isLocalDev = (host === "localhost" || host === "127.0.0.1") && location.port !== "" && location.port !== "80";
  window.APP_CONFIG = {
    API_BASE_URL: isLocalDev ? "http://" + host + ":5001/api" : "/api",
  };
})();
