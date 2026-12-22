# NyiramYuk Desktop — Catatan Perawatan Tanaman

Aplikasi desktop Python ringan berbasis **Tkinter + MySQL (Laragon)** untuk mencatat jadwal siram, pemupukan, dan progres pertumbuhan tanaman tanpa login/akun.

## Fitur Utama
- **Dashboard Langsung Tanpa Login**: Daftar tanaman dengan indikator jadwal siram/pupuk jatuh tempo, pencarian, dan filter kategori (`Buah`, `Bunga`, `Hidroponik`).
- **Tambah & Hapus Tanaman**: Input `nama_tanaman`, `kategori`, `deskripsi` opsional, `interval_siram_hari`, `interval_pupuk_hari`, serta upload foto ke `uploads/plants/` (path relatif disimpan di MySQL).
- **Aksi Cepat**: Tombol **Sudah Disiram** dan **Sudah Dipupuk** yang langsung memperbarui tanggal hari ini & jadwal berikutnya di MySQL.
- **Catatan Pertumbuhan**: Form log untuk tanaman terpilih (`tanggal_catat`, `tinggi_cm` opsional, `jumlah_daun` opsional, `catatan` singkat, dan foto progres ke `uploads/logs/`).
- **Export Excel (`.xlsx`)**: Menggunakan `openpyxl` dengan 2 sheet: `"Daftar Tanaman"` dan `"Catatan Pertumbuhan"`.

---

## Panduan Menjalankan di Laragon (Windows)

1. **Nyalakan MySQL di Laragon**
   - Buka **Laragon**, klik **Start All** (pastikan service **MySQL** berjalan di port `3306`).

2. **Import Database SQL**
   - Klik **Database** di Laragon (HeidiSQL / phpMyAdmin).
   - Import file `sql/db_nyiramyuk.sql` lalu jalankan (*Execute SQL*).
   - Pastikan database `db_nyiramyuk` beserta tabel `plants` dan `growth_logs` sudah terbuat.

3. **Siapkan `.env` dan Dependensi Python**
   ```powershell
   copy .env.example .env
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
   *(Sesuaikan `DB_USER` / `DB_PASSWORD` di `.env` jika MySQL Laragon Anda memakai password).*

4. **Jalankan Aplikasi Desktop**
   ```powershell
   python app_desktop.py
   ```

---

## Catatan Opsional: Build `.exe` dengan PyInstaller

Untuk membungkus aplikasi menjadi satu file `.exe` tanpa jendela konsol:

```powershell
pip install pyinstaller
pyinstaller --noconsole --onefile --name NyiramYuk app_desktop.py
```

- File hasil build ada di `dist/NyiramYuk.exe`.
- Letakkan `.env` dan folder `uploads/` di folder yang sama dengan `NyiramYuk.exe`, lalu pastikan MySQL Laragon sedang berjalan saat aplikasi dibuka.
