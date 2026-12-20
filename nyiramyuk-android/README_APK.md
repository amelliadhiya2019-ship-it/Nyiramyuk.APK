# Cara Build File `.apk` NyiramYuk Gratis via GitHub Actions

Project di folder `nyiramyuk-android/` ini adalah aplikasi Android **100% Offline** (tidak perlu domain, tidak perlu server/DomCloud, semua data & foto tersimpan lokal di HP menggunakan IndexedDB).

Untuk menghasilkan file **`app-debug.apk`** siap install di HP Android tanpa perlu install Android Studio:

1. Buat repository baru di [github.com/new](https://github.com/new) (misalnya `nyiramyuk-apk`).
2. Klik **`uploading an existing file`**, lalu *drag & drop* **seluruh isi folder `nyiramyuk-android/`** (pastikan folder `.github`, `app`, `build.gradle.kts`, `settings.gradle.kts`, `gradle.properties` ikut terunggah) &rarr; klik **Commit changes**.
3. Buka tab **Actions** di repository GitHub Anda:
   - Workflow **Build NyiramYuk APK** akan berjalan otomatis (~2 menit).
   - Setelah centang hijau, klik workflow tersebut &rarr; scroll ke bawah ke bagian **Artifacts** &rarr; klik **`NyiramYuk-APK`** untuk mengunduh file `.zip` berisi `app-debug.apk`.
4. Ekstrak dan install `app-debug.apk` di HP Android Anda!
