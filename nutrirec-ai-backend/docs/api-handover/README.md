# Serah terima API NutriRec AI Hybrid

Demo akademik **Random Forest run 002**, bukan nasihat medis atau jaminan bebas alergen. Alur aplikasi: peramban mengakses Laravel; hanya server Laravel yang mengirim `X-API-Key` ke FastAPI. Postman menguji FastAPI secara langsung.

## Menjalankan frontend dan demonstrasi PBL

Sebelum mengikuti [panduan UI khusus](UI_TEAM_HANDOFF.md), baca batas route Laravel: browser hanya memiliki dua proxy yang benar-benar tersedia, reference data dan Hybrid recommendation. Koleksi Postman memanggil FastAPI langsung sebagai klien tepercaya, bukan sebagai pola browser.

1. Dari `laravel/` di repo aplikasi, jalankan `composer install` dan `npm ci`. ZIP ini berisi kontrak dan panduan, bukan kode aplikasi. Hanya untuk instalasi baru tanpa `.env`, salin `.env.example` ke `.env` lalu jalankan `php artisan key:generate`. Jangan mengganti kunci instalasi lama.
2. Ikuti [konfigurasi server](API_INTEGRATION_GUIDE.md). Gunakan `NUTRIREC_AI_API_URL=https://nutrirec-ai-hybrid-api-production.up.railway.app` dan isi kunci melalui konfigurasi privat Laravel, bukan variabel `VITE_*`. Untuk demo lokal tanpa DB sesi, pilih `SESSION_DRIVER=file` dan `CACHE_STORE=array`.
3. Jalankan `php artisan config:clear`, `npm run build`, lalu `php artisan serve --host=127.0.0.1`. Buka alamat yang dicetak. Jika opsi tidak muncul, cek `/ready` pada API, konfigurasi server dan [kode respons](ERROR_CODES.md). Untuk 503, tunggu lalu coba lagi; jangan membuat skor pengganti.
4. Demonstrasikan Sedang, Protein, tanpa alergi. Jelaskan skor pada kartu terbaik, bukan probabilitas medis. Buka informasi alergen. Pilih Personalisasi Ulang, ulangi dengan Telur, jelaskan hasil kosong karena bukti tidak cukup, lalu tekan Selesai. Jangan gunakan data kesehatan peserta.

## Menjalankan koleksi

Impor collection dan `NutriRec_AI_Hybrid.postman_environment.json`. Environment menunjuk production dengan `api_key` kosong. Jangan ekspor environment terisi. Request negatif autentikasi di nested group berlabel QA-only dan **jangan dijalankan terhadap production**. Protected positive request juga memerlukan key privat dan tidak diuji ulang selama dokumentasi handover. Jalankan seluruh 21 request hanya pada QA dengan key QA, untuk server yang mengizinkan skenario payload sintetis. UI browser tetap memakai Laravel proxy, bukan Postman direct.


## Panduan

- [Delapan endpoint dan skema](API_ENDPOINT_REFERENCE.md) · [Autentikasi](AUTHENTICATION_GUIDE.md) · [Kode respons](ERROR_CODES.md)
- [Arsitektur](ARCHITECTURE.md) · [Integrasi](API_INTEGRATION_GUIDE.md) · [Contoh Laravel](Laravel_Integration_Example.md)
- [Kartu model](MODEL_CARD.md) · [Katalog dan audit sumber](DATASET_INFORMATION.md)

[Panduan UI](UI_TEAM_HANDOFF.md) · [Integrasi Laravel](FRONTEND_LARAVEL_INTEGRATION.md) · [Validasi lokal](LOCAL_VALIDATION_REPORT.md) · [API Railway dan Newman](LIVE_API_TEST_REPORT.md) · [E2E peramban](END_TO_END_TEST_REPORT.md) · [OpenAPI](openapi.json). Pada 30 Desember 2026, seluruh delapan path dan skema snapshot cocok dengan API live `https://nutrirec-ai-hybrid-api-production.up.railway.app`. Newman 22 requests dan 46 assertions lulus pada Phase 20D. Protected request sukses tidak diuji ulang selama persiapan dokumen ini. Hasil mode ketat dapat kosong meski tanpa alergi. Metadata sumber bukan verifikasi ahli.

**Authentication test status:** collection includes negative no-key and invalid-key requests for an authorized test server. Do not run those against production. Positive protected endpoint requests in this collection require a valid private key and were not run during documentation-only handover preparation. Use a local QA server to exercise all 21 remaining scenarios.
