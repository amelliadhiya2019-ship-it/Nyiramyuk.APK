# Panduan Deployment NyiramYuk ke DomCloud (`nyiramyuk.my.id`)

Panduan ini menjelaskan langkah-langkah lengkap men-deploy aplikasi Flask **NyiramYuk** ke hosting **DomCloud** dan menghubungkan custom domain **nyiramyuk.my.id** dari **Domainesia** agar online 24 jam nonstop dengan HTTPS (SSL gratis).

---

## 1. Upload Project ke DomCloud

Anda bisa mengunggah project menggunakan **GitHub/Git** (direkomendasikan) atau **SFTP / File Manager** di dashboard DomCloud:

1. Login ke [DomCloud Dashboard](https://my.domcloud.co/).
2. Klik **Create Host / New Website**, pilih template **Python (Flask / Gunicorn)** atau **Custom**.
3. Masukkan domain `nyiramyuk.my.id` (atau subdomain sementara terlebih dahulu, lalu ubah ke `nyiramyuk.my.id`).
4. Upload seluruh isi folder project ini ke direktori root aplikasi (biasanya `~/public_html` atau `~/app` sesuai konfigurasi host DomCloud Anda). Pastikan file berikut ikut terunggah:
   - `app.py`, `wsgi.py`, `passenger_wsgi.py`, `db_config.py`
   - `requirements.txt`, `schema.sql`, `.env.example`
   - Folder `templates/`, `static/`, dan `utils/`
5. Pastikan folder upload memiliki izin tulis:
   ```bash
   mkdir -p static/uploads/growth_photos
   chmod 755 static/uploads/growth_photos
   ```

---

## 2. Import `schema.sql` ke Database MySQL di DomCloud

1. Buka **DomCloud Dashboard** &rarr; pilih website Anda &rarr; buka menu **Database / MySQL** (atau **phpMyAdmin**).
2. Catat informasi database yang dibuat oleh DomCloud:
   - `DB_HOST` (umumnya `127.0.0.1` atau `localhost`)
   - `DB_NAME` (nama database Anda)
   - `DB_USER` (username database)
   - `DB_PASS` (password database)
3. Masuk ke **phpMyAdmin** (atau via SSH MySQL CLI):
   - Pilih database Anda di sidebar kiri.
   - Buka tab **Import** &rarr; pilih file `schema.sql` &rarr; klik **Go / Kirim**.
   - Pastikan 4 tabel (`users`, `plants`, `care_logs`, `growth_logs`) berhasil dibuat tanpa error.

*(Jika melalui SSH CLI:)*
```bash
mysql -u NAMA_USER_DB -p NAMA_DATABASE < schema.sql
```

---

## 3. Set Environment Variables & Jalankan Aplikasi

1. Duplikat `.env.example` menjadi `.env` di folder project pada server DomCloud:
   ```bash
   cp .env.example .env
   nano .env
   ```
2. Isi variabel berikut dengan kredensial asli Anda:
   ```env
   SECRET_KEY=isi-string-acak-panjang-minimal-32-karakter
   FLASK_ENV=production
   FLASK_DEBUG=0

   DB_HOST=127.0.0.1
   DB_PORT=3306
   DB_USER=user_db_domcloud
   DB_PASS=password_db_domcloud
   DB_NAME=nama_db_domcloud
   MAX_UPLOAD_MB=5
   ```
3. Install dependensi Python di virtual environment server:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
4. Konfigurasi runner DomCloud (Nginx + Gunicorn / Passenger):
   - Jika menggunakan **NGINX / Gunicorn** di DomCloud, jalankan di background / systemd / `domcloud.yml`:
     ```bash
     gunicorn --bind 127.0.0.1:8000 --workers 2 --threads 2 wsgi:application
     ```
   - Jika DomCloud menggunakan **Phusion Passenger**, file `passenger_wsgi.py` sudah tersedia dan otomatis membaca `application`.
5. Uji endpoint kesehatan aplikasi:
   Buka `https://nyiramyuk.my.id/health` — jika konfigurasi benar, akan muncul `{"db":"connected","status":"ok"}`.

---

## 4. Hubungkan Custom Domain `nyiramyuk.my.id` dari Domainesia ke DomCloud

Agar domain `nyiramyuk.my.id` mengarah ke server DomCloud Anda dan aktif 24 jam nonstop dengan SSL/HTTPS:

### Langkah A: Cek Alamat IP / Hostname Server DomCloud
1. Buka **DomCloud Dashboard** &rarr; pilih website Anda &rarr; buka tab **Manage** / **Domains** / **Info**.
2. Catat **IP Address (IPv4)** server DomCloud Anda (misalnya `xxx.xxx.xxx.xxx`) atau **CNAME target** yang tertera di panel DomCloud.
3. Pastikan `nyiramyuk.my.id` dan `www.nyiramyuk.my.id` sudah ditambahkan di daftar **Domains** pada panel DomCloud.

### Langkah B: Atur DNS Record di Domainesia
1. Login ke **MyDomainesia** (`my.domainesia.com`).
2. Masuk ke menu **Domains** &rarr; pilih domain **`nyiramyuk.my.id`**.
3. Pastikan Nameserver menggunakan **Default Nameserver Domainesia** (jika ingin kelola DNS dari Domainesia), lalu buka menu **DNS Management / Kelola DNS**.
4. Tambahkan/ubah DNS Record berikut (hapus A Record / CNAME lama yang bentrok jika ada):

   | Type | Name / Host | Value / Target | TTL |
   | :--- | :--- | :--- | :--- |
   | **A** | `@` (atau kosong / `nyiramyuk.my.id`) | `<IPv4_Server_DomCloud>` | `3600` (atau Auto) |
   | **CNAME** | `www` | `nyiramyuk.my.id` | `3600` (atau Auto) |

   *(Alternatif jika DomCloud memberikan target hostname CNAME khusus untuk `www`, arahkan `www` ke hostname tersebut).*

5. Klik **Save / Simpan Perubahan**.

### Langkah C: Propagasi DNS & Aktifkan SSL (HTTPS)
1. Tunggu propagasi DNS (biasanya **5–30 menit**, maksimal 24 jam). Anda bisa mengecek apakah IP sudah mengarah ke DomCloud lewat `dnschecker.org` atau perintah `nslookup nyiramyuk.my.id`.
2. Setelah DNS mengarah ke IP DomCloud, masuk kembali ke **DomCloud Dashboard** &rarr; **SSL / HTTPS** &rarr; klik **Issue / Renew Let's Encrypt SSL** untuk `nyiramyuk.my.id` dan `www.nyiramyuk.my.id`.
3. Aktifkan opsi **Force HTTPS** agar semua trafik otomatis terenkripsi (`https://nyiramyuk.my.id`).

Sekarang **NyiramYuk** online 24/7 di `https://nyiramyuk.my.id`!
