#!/bin/bash
# Instalasi aplikasi Pesan Ruangan pada satu EC2 Ubuntu 24.04 (Nginx + Flask/Gunicorn).
# Jalankan dari root repository:  sudo bash deploy/setup-ec2.sh
set -euo pipefail

APP_DIR=/opt/pesan-ruangan
WEB_DIR=/var/www/pesan-ruangan
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "[1/5] Instal paket sistem"
apt-get update -y
apt-get install -y nginx python3-venv python3-pip

echo "[2/5] Salin kode"
mkdir -p "$APP_DIR" "$WEB_DIR"
rsync -a --delete --exclude '.venv' --exclude 'data' "$REPO_DIR/backend/" "$APP_DIR/backend/"
rsync -a --delete "$REPO_DIR/frontend/" "$WEB_DIR/"

echo "[3/5] Siapkan virtualenv back-end"
python3 -m venv "$APP_DIR/backend/.venv"
"$APP_DIR/backend/.venv/bin/pip" install -q -r "$APP_DIR/backend/requirements.txt"
if [ ! -f "$APP_DIR/backend/.env" ]; then
  cat > "$APP_DIR/backend/.env" <<ENV
APP_ENV=production
SECRET_KEY=$(openssl rand -hex 32)
DATA_FILE=$APP_DIR/backend/data/data.json
CORS_ORIGINS=*
APP_TIMEZONE=Asia/Jakarta
ENV
fi
mkdir -p "$APP_DIR/backend/data"
chown -R ubuntu:ubuntu "$APP_DIR"

echo "[4/5] Aktifkan service back-end"
cp "$REPO_DIR/deploy/pesan-ruangan-api.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now pesan-ruangan-api
systemctl restart pesan-ruangan-api

echo "[5/5] Konfigurasi Nginx"
cp "$REPO_DIR/deploy/nginx.conf" /etc/nginx/sites-available/pesan-ruangan
ln -sf /etc/nginx/sites-available/pesan-ruangan /etc/nginx/sites-enabled/pesan-ruangan
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

sleep 2
curl -fsS http://127.0.0.1/api/health && echo
echo "Selesai. Buka http://<public-ip>/ di browser."
