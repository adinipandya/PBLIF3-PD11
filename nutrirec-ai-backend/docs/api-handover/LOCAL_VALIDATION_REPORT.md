# Validasi lokal NutriRec AI

## Phase 20A — 30 Desember 2026

Docker Desktop 29.8.2 pada ARM menjalankan image API linux/amd64 sebagai 10001:10001. MySQL 8.4.13 lokal ARM dimulai dari kosong; MySQL 9.7.4 linux/amd64 memakai digest deployment Railway dan skema QA 0007 kosong sebelum startup. Keduanya mencapai 0008, 20 makanan, 11 kategori, 52 pasangan unik. Dry-run dan apply pertama 52; setelah restart API, seluruh relasi identik, apply ulang nol, 52 unchanged. Sumber 20/13/19; seluruh status verifikasi tetap Belum diverifikasi.

Health dan ready 200, koneksi DB, referensi, foods, statistik, CBF, autentikasi dan kasus negatif lulus. Newman 6.2.3: masing-masing 22 request, 46 asersi, nol kegagalan. RF run 002, alpha 0,5, lima request sebelum dan sesudah restart pada setiap DB, toleransi skor absolut 1e-8, ID 10/9/7, skor 92,99/83,61/80,46. Fallback diuji melalui proses terpisah di image dengan direktori model sengaja tidak tersedia; API utama tetap tanpa fallback. Pilihan alergi tunggal/ganda tidak menghasilkan kandidat. Snapshot OpenAPI diambil dari image dan cocok pada kedua target. `pip check` lulus.

Regresi baru: pytest 305 lulus, 5 dilewati, 2 peringatan; PHPUnit 11 lulus, 26 asersi; JavaScript 10 lulus; Vite berhasil. [E2E](END_TO_END_TEST_REPORT.md). Tidak ada migrasi atau impor produksi. Kesiapan produksi masih bergantung pada verifikasi skema, revisi, katalog dan backup Railway.

## Baseline SQLite — 29 Desember 2026

SQLite disalin melalui backup API. Target diuji dengan jalur aktual koneksi dan identitas berkas. Revisi salinan berubah dari 0007 menjadi 0008. Dry-run mencakup 52 pasangan, penulisan pertama 52 dan ulangan 0 (52 tidak berubah). Pemeriksaan integritas berhasil, tanpa duplikasi atau pelanggaran kunci asing. Semua kolom lama pada enam tabel aplikasi identik dengan sumber. Metadata: 20 tag eksplisit, 13 nama/uraian, 19 belum pasti. Tidak ada persetujuan ahli atau pemeriksaan pengelola yang direkayasa.

Riwayat: pada tahap terdahulu, migrasi tanpa pengalihan sempat mengenai basis utama. Revisi dikembalikan ke 0007 sebelum audit diterapkan di sana. Pada putaran ini checksum awal dan akhir basis utama identik; kedua konfigurasi lingkungan juga tidak berubah.

Regresi: 305 tes backend lulus, 5 dilewati (4 bergantung pada survei nyata/izin dan 1 memerlukan katalog historis cleanup-003). Dua peringatan deprekasi dependensi. JavaScript 10 lulus; PHPUnit 11 lulus, 26 asersi. Pengulangan PHPUnit dengan APP_ENV development yang diwarisi menghasilkan lima HTTP 419; sembilan tes proxy lulus kembali dengan APP_ENV testing. Build Vite berhasil dengan peringatan fontaine opsional.

Uji HTTP sebelumnya: 12 respons 200, 3 respons 400, 2 respons 401, 1 respons 404 dan 4 respons 422.

## Phase 19 — 30 Desember 2026

PHPUnit dijalankan ulang dalam satu proses dengan APP_ENV=testing, SQLite :memory: dan sesi array: 11/11, 26 asersi tanpa mengubah CSRF. Sebelas tes backend terkait demo ML dan importer lulus. Angka regresi penuh di atas tetap baseline, bukan eksekusi ulang.

MySQL 8.4.13 disposable pada socket lokal privat: migrasi kosong hingga 0007, lalu entrypoint hingga 0008, seed Excel 20 makanan dan 52 pasangan. Dry-run 52, apply 52, apply ulang 0, 52 tidak berubah. Setelah restart proses, semua baris relasi identik. Distribusi sumber 20/13/19. Dua rangkaian lima permintaan Sedang/Protein tanpa alergi memberi ID 10/9/7 dengan skor 92,99/83,61/80,46, RF run 002, alpha 0,5 tanpa fallback. OpenAPI lokal identik dengan snapshot.

Newman 6.2.3 menjalankan koleksi pada API lokal tersebut: 22 request, 46 asersi, nol kegagalan. Berkas runtime mengikuti COPY deployment, tetapi memakai paket Python lokal, bukan image. Docker CLI 29.8.2 tersedia, daemon tidak terhubung. Pemeriksaan Railway hanya baca: health, ready dan OpenAPI HTTP 200; versi 0.1.0 dan delapan jalur sama, namun skema live belum memuat status_sumber. Belum ada rilis baru.
