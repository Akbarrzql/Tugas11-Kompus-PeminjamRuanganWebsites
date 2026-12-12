# Pesan Ruangan

Aplikasi web pemesanan ruangan kampus (Telkom University) untuk Tugas 11 mata kuliah
**CAK3EAB3 Komputasi Awan dan Terdistribusi**, Soal 2.

Kelompok **Al Masykuri** (IF-48-07):

| Nama | NIM |
| --- | --- |
| Pangeran Clevario Decaesario | 103012400148 |
| Raditya Kemal Thooriq | 103012430039 |
| Akbar Rizqullah Putra Susanto | 103012430043 |

Aplikasi terdiri dari dua bagian yang berkomunikasi lewat **protokol HTTP** (REST API, JSON):

```
Browser ──HTTP──▶ Front-end (HTML/CSS/JS statis, Nginx)
                     │  fetch()  GET/POST/PUT/PATCH/DELETE  /api/...
                     ▼
                  Back-end (Flask REST API, port 5001) ──▶ data.json
```

- **Front-end** (`frontend/`): HTML, CSS, dan JavaScript murni (tanpa build step), mengikuti
  wireframe Soal 1 (warna `#2563EB`/`#F59E0B`, font Inter + Poppins, sidebar 232 px).
- **Back-end** (`backend/`): Python Flask. Data disimpan di file `data.json` (pengganti database
  sesuai ketentuan proyek) dengan file lock dan penulisan atomik, sehingga aman dipakai beberapa
  worker atau instance yang me-mount file yang sama (misalnya Amazon EFS pada arsitektur Soal 5).

## Fitur

| Use case | Halaman | Status |
| --- | --- | --- |
| UC-01 Registrasi | `register.html` | ✅ |
| UC-02 Login (+ "Ingat saya") | `login.html` | ✅ |
| Beranda: statistik dan pemesanan terbaru | `dashboard.html` | ✅ |
| UC-03 Lihat ruangan: cari, filter gedung, detail, jadwal terisi | `rooms.html` | ✅ |
| UC-04 Cek ketersediaan (anti bentrok, langsung saat mengisi form) | `booking-form.html` | ✅ |
| UC-05 Pesan ruangan (status awal *Menunggu*) | `booking-form.html` | ✅ |
| UC-06 Riwayat pemesanan dan pembatalan | `bookings.html` | ✅ |
| UC-07 Kelola ruangan (admin): tambah, ubah, hapus | `rooms.html` (modal) | ✅ |
| UC-08 Persetujuan pemesanan (admin): setujui atau tolak + alasan | `bookings.html` | ✅ |
| Kelola pengguna (admin): ubah peran, hapus | `users.html` | ✅ |
| Profil: ubah data diri dan kata sandi | `profile.html` | ✅ |
| Lupa kata sandi via email | – | ⏳ belum (sementara reset lewat admin) |

Aturan bisnis yang ditegakkan oleh back-end:

- Jadwal tidak boleh bentrok dengan pemesanan lain yang berstatus *Menunggu* atau *Disetujui*.
  Pengecekan dilakukan di dalam transaksi terkunci, jadi dua permintaan bersamaan tidak bisa memesan slot yang sama.
- Jam pemesanan 07:00–21:00, tanggal dan jam mulai tidak boleh di masa lalu.
- Pemesanan *Disetujui* yang waktunya sudah lewat otomatis tampil sebagai *Selesai*.
- Ruangan yang masih punya pemesanan aktif tidak bisa dihapus.
- Mahasiswa hanya melihat pemesanannya sendiri; aksi admin dilindungi peran (HTTP 403).

## Menjalankan secara lokal

Prasyarat: Python 3.10+.

**1. Back-end** (terminal pertama):

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # isi SECRET_KEY dan konfigurasi lain (lihat bagian Konfigurasi)
python app.py                    # http://localhost:5001
```

Saat pertama kali dijalankan, `backend/data/data.json` dibuat otomatis dengan data contoh
(12 ruangan dan beberapa pemesanan). Untuk mengembalikan data awal: `python seed.py --reset`.

**2. Front-end** (terminal kedua):

```bash
cd frontend
python3 -m http.server 5500      # http://localhost:5500
```

Buka <http://localhost:5500>. Front-end otomatis memanggil API di `http://localhost:5001/api`
saat dibuka dari localhost, dan `/api` (lewat reverse proxy Nginx) saat di-deploy. Lihat
`frontend/assets/js/config.js`.

**Akun demo** (khusus pengujian, juga tercantum di `backend/seed.py`):

| Peran | Email | Kata sandi |
| --- | --- | --- |
| Admin | `admin@telkomuniversity.ac.id` | `admin12345` |
| Mahasiswa | `pangeran@student.telkomuniversity.ac.id` | `mahasiswa123` |
| Mahasiswa | `raditya@student.telkomuniversity.ac.id` | `mahasiswa123` |
| Mahasiswa | `akbar@student.telkomuniversity.ac.id` | `mahasiswa123` |

**Front-end** tidak memakai library; `frontend/package.json` hanya menyediakan server statis untuk
pengembangan (`npm install` lalu `npm run dev` di folder `frontend`, port 5500). Perintah
`python3 -m http.server 5500` di atas tetap bisa dipakai.

**Menjalankan tes back-end:**

```bash
cd backend
pip install -r requirements-dev.txt
pytest -q
```

## Penerapan Twelve-Factor App

| Faktor | Penerapan di repository ini |
| --- | --- |
| I. Codebase | Satu repository Git berisi `frontend/`, `backend/`, dan `deploy/`. Kode yang sama dipasang ke lokal, staging, dan production; yang berbeda hanya konfigurasinya. |
| II. Dependencies | `backend/requirements.txt` mendeklarasikan semua library back-end dengan versi pasti (`pip install -r requirements.txt` di virtualenv). `requirements-dev.txt` menambah pytest. `frontend/package.json` untuk server statis pengembangan. |
| III. Config | Semua konfigurasi dibaca dari environment variable di `backend/config.py`. Saat pengembangan nilainya diisi lewat `backend/.env` (disalin dari `.env.example`, tidak di-commit). Di server memakai `EnvironmentFile` systemd. Dengan `APP_ENV=production`, back-end menolak jalan bila `SECRET_KEY` tidak diisi. |

Variabel yang tersedia: `APP_ENV`, `SECRET_KEY`, `DATA_FILE`, `CORS_ORIGINS`, `APP_TIMEZONE`, `PORT`,
`TOKEN_TTL`, `TOKEN_TTL_REMEMBER`, `OPEN_TIME`, `CLOSE_TIME` (nilai bawaan dan penjelasan ada di
`backend/.env.example`).

## Dokumentasi API

Base URL: `http://<host>:5001/api` (atau `/api` di belakang Nginx). Semua request dan response
memakai JSON. Endpoint selain register, login, dan health memerlukan header
`Authorization: Bearer <token>` dari endpoint login.

| Method | Endpoint | Akses | Keterangan |
| --- | --- | --- | --- |
| GET | `/health` | publik | Health check (dipakai Load Balancer) |
| POST | `/auth/register` | publik | `{name, nim, email, password, password_confirm}` |
| POST | `/auth/login` | publik | `{email, password, remember}` → `{token, user}` |
| GET | `/auth/me` | login | Data pengguna aktif |
| PUT | `/auth/me` | login | Ubah profil `{name, nim, email}` |
| PUT | `/auth/me/password` | login | `{current_password, password, password_confirm}` |
| GET | `/rooms?q=&building=` | login | Daftar ruangan, dengan pencarian dan filter gedung |
| GET | `/rooms/buildings` | login | Daftar gedung |
| GET | `/rooms/{id}` | login | Detail ruangan + jadwal terisi mendatang |
| POST | `/rooms` | admin | `{name, capacity, building, floor?, facilities?}` |
| PUT | `/rooms/{id}` | admin | Ubah ruangan |
| DELETE | `/rooms/{id}` | admin | Hapus ruangan (409 bila masih ada pemesanan aktif) |
| GET | `/bookings?status=` | login | Mahasiswa: miliknya sendiri; admin: semua |
| GET | `/bookings/availability?room_id=&date=&start_time=&end_time=` | login | Cek bentrok jadwal |
| GET | `/bookings/{id}` | login | Detail pemesanan |
| POST | `/bookings` | login | `{room_id, date, start_time, end_time, purpose}` (409 bila bentrok) |
| PATCH | `/bookings/{id}/cancel` | pemilik/admin | Batalkan pemesanan |
| PATCH | `/bookings/{id}/status` | admin | `{status: "disetujui" \| "ditolak", note?}` |
| GET | `/dashboard` | login | Statistik + 5 pemesanan terbaru |
| GET | `/users?q=&role=` | admin | Daftar pengguna |
| PATCH | `/users/{id}/role` | admin | `{role: "admin" \| "mahasiswa"}` |
| DELETE | `/users/{id}` | admin | Hapus pengguna |

Kode status yang dipakai: `200/201` sukses, `401` belum login atau token tidak valid,
`403` bukan admin, `404` tidak ditemukan, `409` konflik (bentrok jadwal dsb.),
`422` validasi gagal (`{message, errors: {field: pesan}}`).

Contoh dengan `curl`:

```bash
TOKEN=$(curl -s -X POST http://localhost:5001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@telkomuniversity.ac.id","password":"admin12345"}' | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")
curl -s http://localhost:5001/api/rooms -H "Authorization: Bearer $TOKEN"
```

## Deploy ke EC2 (Ubuntu 24.04)

Sesuai Soal 3, satu instance EC2 menjalankan Nginx (front-end) dan Gunicorn (back-end):

```bash
git clone <url-repo> pesan-ruangan && cd pesan-ruangan
sudo bash deploy/setup-ec2.sh
```

Script tersebut menginstal Nginx dan Python, menyalin front-end ke `/var/www/pesan-ruangan`,
menjalankan back-end sebagai service systemd (`deploy/pesan-ruangan-api.service`) di port 5001,
lalu memasang `deploy/nginx.conf` yang meneruskan `/api/` ke back-end. Security Group cukup membuka
port 80 (HTTP) dan 22 (SSH dari IP kelompok).

Untuk arsitektur three-tier Soal 5: front-end tetap di Nginx (tier presentasi), back-end di
instance private subnet (ubah `proxy_pass` ke alamat internal tier aplikasi atau internal ALB),
dan `DATA_FILE` diarahkan ke mount Amazon EFS (misal `/mnt/efs/data.json`). Token login bersifat
stateless (ditandatangani `SECRET_KEY`), jadi semua instance back-end harus memakai `SECRET_KEY`
yang sama.

## Struktur folder

```
backend/
  app.py              # entry point Flask, CORS, error handler, /api/health
  config.py           # konfigurasi dari environment variable
  storage.py          # penyimpanan data.json (file lock + atomic write)
  auth.py             # token Bearer + dekorator login/admin
  utils.py            # validasi, waktu, serialisasi, cek bentrok
  seed.py             # data awal & akun demo
  routes/             # auth_routes, rooms, bookings, users, dashboard
  tests/test_api.py   # pengujian API (pytest)
frontend/
  *.html              # login, register, dashboard, rooms, booking-form, bookings, users, profile
  assets/css/style.css
  assets/js/          # config, api (klien HTTP), ui (komponen), layout (sidebar), pages/*
deploy/               # nginx.conf, service systemd, setup-ec2.sh
```
