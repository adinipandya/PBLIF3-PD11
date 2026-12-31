# Integrasi API dengan Laravel

## Konfigurasi server

Contoh lokal; isikan kunci hanya melalui konfigurasi privat server. Untuk jaringan luar gunakan URL HTTPS yang telah dikonfirmasi pengelola.

```dotenv
NUTRIREC_AI_API_URL=http://127.0.0.1:8000
NUTRIREC_AI_API_ACCESS_TOKEN=
NUTRIREC_AI_CONNECT_TIMEOUT=5
NUTRIREC_AI_TIMEOUT=30
```

Laravel membaca `services.nutrirec_ai` dari `config/services.php`. Proxy UI yang tersedia saat ini hanya GET reference data dan POST Hybrid yang terdaftar di `routes/web.php`. GET foods/detail/statistics dan POST CBF belum diproksi Laravel. Jika konfigurasi server berubah, jalankan `php artisan config:clear` di direktori Laravel. Jangan meneruskan kunci ke peramban.

## Alur pengguna

1. Peramban meminta `GET /ai/reference-data`. Laravel memanggil `GET /api/v1/reference-data`. Gunakan ID hasil API, bukan indeks opsi atau jumlah pilihan tetap.
2. Kirim JSON ke `POST /ai/recommendations/hybrid` pada origin Laravel dengan proteksi CSRF. Validasi ID positif, keunikan dan konsistensi daftar alergi sesuai [kontrak](API_ENDPOINT_REFERENCE.md). Jangan mengubah pilihan alergi untuk memperoleh hasil.
3. Laravel mengirim permintaan ke `POST /api/v1/recommendations/hybrid` dengan `X-API-Key`. Periksa HTTP, tipe data, versi, metode, penanda fallback, jumlah dan rentang skor sebelum menampilkan hasil. Lihat [contoh](Laravel_Integration_Example.md) dan [penanganan galat](ERROR_CODES.md).
4. Tampilkan `peringatan` pada hasil berisi maupun kosong. Jika `jumlah_kandidat=0`, tampilkan `pesan_kosong`, tanpa menu pengganti atau panggilan ulang tanpa alergi. Jika ada hasil, pertahankan urutan API dan tampilkan porsi serta gizi per kandidat.
5. Pada `hybrid` dengan `fallback_digunakan=false`, tampilkan `skor_hybrid` sebagai skor utama, CBF dan ML sebagai rincian. Pada `content_based_fallback` dengan `fallback_digunakan=true`, beri label **CBF cadangan** dan jangan tampilkan prediksi ML. Pembulatan hanya untuk tampilan. Skor bukan peluang keamanan.

Koleksi Postman memeriksa endpoint FastAPI, bukan rute Laravel. Ada 21 skenario termasuk negative-auth bertanda QA-only; jangan jalankan collection penuh ke production. Uji positif run 002 harus menghasilkan kandidat dengan skor ML; respons kosong atau fallback tidak membuktikan bahwa inferensi berhasil.
