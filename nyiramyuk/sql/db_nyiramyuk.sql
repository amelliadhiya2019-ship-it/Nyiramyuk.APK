-- Database schema & sample data untuk NyiramYuk Desktop (Tkinter + MySQL Laragon)
-- Import via HeidiSQL / phpMyAdmin di Laragon

CREATE DATABASE IF NOT EXISTS db_nyiramyuk
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE db_nyiramyuk;

DROP TABLE IF EXISTS growth_logs;
DROP TABLE IF EXISTS plants;

CREATE TABLE plants (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nama_tanaman VARCHAR(120) NOT NULL,
  kategori ENUM('Buah', 'Bunga', 'Hidroponik') NOT NULL DEFAULT 'Buah',
  deskripsi TEXT NULL,
  interval_siram_hari INT NOT NULL DEFAULT 2,
  interval_pupuk_hari INT NOT NULL DEFAULT 7,
  terakhir_disiram DATE NULL,
  jadwal_siram_berikutnya DATE NULL,
  terakhir_dipupuk DATE NULL,
  jadwal_pupuk_berikutnya DATE NULL,
  photo_path VARCHAR(255) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE growth_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  plant_id INT NOT NULL,
  tanggal_catat DATE NOT NULL,
  tinggi_cm DECIMAL(6, 2) NULL,
  jumlah_daun INT NULL,
  catatan TEXT NOT NULL,
  photo_path VARCHAR(255) NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_growth_logs_plant
    FOREIGN KEY (plant_id) REFERENCES plants(id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Data contoh awal (tanggal relatif terhadap CURDATE() agar status langsung aktif)
INSERT INTO plants (
  nama_tanaman, kategori, deskripsi,
  interval_siram_hari, interval_pupuk_hari,
  terakhir_disiram, jadwal_siram_berikutnya,
  terakhir_dipupuk, jadwal_pupuk_berikutnya,
  photo_path
) VALUES
(
  'Stroberi Mencir',
  'Buah',
  'Diletakkan di teras depan dengan sinar matahari pagi langsung sekitar 4-5 jam. Media tanam sekam bakar, tanah humus, dan kompos matang.',
  2, 7,
  DATE_SUB(CURDATE(), INTERVAL 2 DAY), CURDATE(),
  DATE_SUB(CURDATE(), INTERVAL 6 DAY), DATE_ADD(CURDATE(), INTERVAL 1 DAY),
  'uploads/plants/sample_stroberi.png'
),
(
  'Selada Butterhead',
  'Hidroponik',
  'Sistem sumbu sederhana di rak jendela dapur. Cek ketinggian air bak setiap dua hari agar akar tetap lembap.',
  2, 7,
  DATE_SUB(CURDATE(), INTERVAL 3 DAY), DATE_SUB(CURDATE(), INTERVAL 1 DAY),
  DATE_SUB(CURDATE(), INTERVAL 5 DAY), DATE_ADD(CURDATE(), INTERVAL 2 DAY),
  'uploads/plants/sample_selada.png'
),
(
  'Anggrek Bulan Putih',
  'Bunga',
  'Media arang dan sabut kelapa. Hindari cahaya matahari langsung, cukup semprot halus di pagi hari.',
  3, 14,
  CURDATE(), DATE_ADD(CURDATE(), INTERVAL 3 DAY),
  DATE_SUB(CURDATE(), INTERVAL 4 DAY), DATE_ADD(CURDATE(), INTERVAL 10 DAY),
  'uploads/plants/sample_anggrek.png'
),
(
  'Tomat Ceri Balkon',
  'Buah',
  'Sedang berbuah lebat di balkon lantai dua. Beri ajir bambu agar batang utama tetap tegak saat berangin.',
  2, 7,
  DATE_SUB(CURDATE(), INTERVAL 1 DAY), DATE_ADD(CURDATE(), INTERVAL 1 DAY),
  DATE_SUB(CURDATE(), INTERVAL 7 DAY), CURDATE(),
  'uploads/plants/sample_tomat.png'
),
(
  'Melati Kampung',
  'Bunga',
  'Stek batang baru ditanam di pot terakota samping pagar. Pangkas ujung ranting setiap bulan.',
  2, 14,
  CURDATE(), DATE_ADD(CURDATE(), INTERVAL 2 DAY),
  DATE_SUB(CURDATE(), INTERVAL 10 DAY), DATE_ADD(CURDATE(), INTERVAL 4 DAY),
  NULL
),
(
  'Basil Hidroponik',
  'Hidroponik',
  'Tumbuh di botol kaca daur ulang dekat jendela timur. Petik pucuk daun secara berkala agar rimbun.',
  3, 7,
  DATE_SUB(CURDATE(), INTERVAL 1 DAY), DATE_ADD(CURDATE(), INTERVAL 2 DAY),
  DATE_SUB(CURDATE(), INTERVAL 3 DAY), DATE_ADD(CURDATE(), INTERVAL 4 DAY),
  NULL
);

INSERT INTO growth_logs (plant_id, tanggal_catat, tinggi_cm, jumlah_daun, catatan, photo_path) VALUES
(1, DATE_SUB(CURDATE(), INTERVAL 2 DAY), 18.00, 12, 'Dua kuntum bunga putih mulai mekar sempurna dan daun muda tampak segar berwarna hijau cerah.', NULL),
(1, DATE_SUB(CURDATE(), INTERVAL 8 DAY), 16.50, 10, 'Pemangkasan dua helai daun tua di bagian bawah agar nutrisi fokus ke tunas bunga baru.', NULL),
(1, DATE_SUB(CURDATE(), INTERVAL 15 DAY), 15.00, 8, 'Pindah tanam ke pot keramik putih ukuran 22 cm dan diberi pupuk kompos awal.', NULL);
