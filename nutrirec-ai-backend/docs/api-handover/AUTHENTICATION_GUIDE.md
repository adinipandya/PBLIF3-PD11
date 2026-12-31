# Autentikasi

`/health`, `/ready`, `/docs` dan `/openapi.json` bersifat publik. OpenAPI production menetapkan `X-API-Key` pada enam endpoint terlindungi di `/api/v1`. Dalam handover ini GET publik diuji read-only; akses positif dengan key ke protected endpoint tidak diuji ulang. Mode `development` dapat melewati pemeriksaan kunci dan tidak cocok untuk uji negatif autentikasi.

- **Postman:** impor lingkungan kosong. Periksa tujuan `base_url` sebelum mengisi `api_key` lokal. Header permintaan terlindungi adalah `X-API-Key: {{api_key}}`. Jangan ekspor atau sinkronkan nilai rahasia. Uji negatif menghilangkan header atau memakai teks tidak valid.
- **Laravel:** simpan `NUTRIREC_AI_API_ACCESS_TOKEN` hanya di server. Gunakan saluran privat untuk distribusi. Jangan menaruh nilai di Git, Blade, JavaScript, `VITE_*`, penyimpanan peramban, log, tangkapan layar atau laporan.
- **FastAPI:** server memeriksa `API_ACCESS_TOKEN`. Jika konfigurasi valid, kunci hilang atau salah menghasilkan 401. Konfigurasi tidak tersedia atau tidak memenuhi syarat menghasilkan 503. Laravel menyamarkan 401 dari FastAPI sebagai 503.

Gunakan HTTPS untuk koneksi jarak jauh. Jangan gunakan ulang kredensial layanan lain. Jika terjadi kebocoran, hentikan pemakaian kunci dan minta pengelola merotasinya.
