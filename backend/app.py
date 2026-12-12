"""Back-end REST API aplikasi Pesan Ruangan (Flask).

Front-end berkomunikasi dengan back-end melalui protokol HTTP
(request/response JSON) pada prefix /api.

Jalankan (pengembangan):
    python app.py                     -> http://localhost:5001
Produksi (EC2):
    gunicorn -w 2 -b 0.0.0.0:5001 app:app
"""
import logging
import os

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from config import Config, validate
from routes import auth_routes, bookings, dashboard, rooms, users
from seed import seed
from storage import JsonStore
from utils import ApiError, now_iso


def create_app(overrides=None):
    validate(Config)
    app = Flask(__name__)
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    app.store = JsonStore(app.config["DATA_FILE"])
    if seed(app.store, tz_name=app.config["TIMEZONE"]):
        app.logger.info("data.json belum ada, data awal dibuat di %s", app.config["DATA_FILE"])

    for module in (auth_routes, rooms, bookings, users, dashboard):
        app.register_blueprint(module.bp)

    # ---- CORS: izinkan front-end (origin lain) memanggil API via HTTP ----
    allowed = [o.strip() for o in app.config["CORS_ORIGINS"].split(",") if o.strip()]

    @app.after_request
    def add_cors_headers(response):
        origin = request.headers.get("Origin")
        if "*" in allowed:
            response.headers["Access-Control-Allow-Origin"] = "*"
        elif origin in allowed:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        response.headers["Access-Control-Max-Age"] = "600"
        return response

    # ---- error handler: semua error dikembalikan sebagai JSON ----
    @app.errorhandler(ApiError)
    def handle_api_error(err):
        return err.to_response()

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        messages = {404: "Endpoint tidak ditemukan.", 405: "Metode HTTP tidak diizinkan."}
        return jsonify({"message": messages.get(err.code, err.description)}), err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception("Kesalahan tak terduga: %s", err)
        return jsonify({"message": "Terjadi kesalahan pada server."}), 500

    # ---- health check (dipakai Load Balancer / ALB) ----
    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "time": now_iso(), "instance": os.uname().nodename})

    return app


app = create_app()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
