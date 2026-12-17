# NutriRec AI API — Panduan Integrasi Tim UI

Dokumen ini mengikuti OpenAPI yang diekspor dari source backend. Server deployment belum dibuat; ganti `<BASE_URL>` dengan URL yang diberikan dashboard setelah deployment disetujui dan dijalankan.

## Koneksi

- Lokal: `http://127.0.0.1:8000`
- Dokumentasi interaktif: `<BASE_URL>/docs`
- OpenAPI JSON: `<BASE_URL>/openapi.json`
- Health: `GET /health` (liveness; tidak mengecek DB/model)
- Readiness: `GET /ready` (memeriksa koneksi DB)
- Deployment prototipe mewajibkan header `X-API-Key` pada seluruh `/api/v1/*`. Simpan key hanya di backend Laravel/server, jangan di Blade atau JavaScript browser. Pengembangan lokal (`APP_ENV=development`) tidak mewajibkannya.
- Jika memakai layanan terisolasi `APP_ENV=demo` dan `DEMO_MODE=true`, key juga wajib. Respons hybrid menambahkan peringatan `MODE DEMO`; kandidat dapat berasal dari relasi alergen yang belum diverifikasi. Filter masih mengecualikan ID alergen yang dipilih bila ID tersebut tercatat, tetapi katalog demo tidak boleh diperlakukan sebagai bukti aman.

## Endpoint yang tersedia

| Method | Path | Kegunaan |
|---|---|---|
| GET | `/health` | Liveness aplikasi |
| GET | `/ready` | Kesiapan koneksi database |
| GET | `/api/v1/reference-data` | Target kalori, prioritas nutrisi, ID alergen |
| GET | `/api/v1/foods` | Katalog dan informasi gizi/alergen tercatat |
| GET | `/api/v1/foods/{id_makanan}` | Detail menu |
| GET | `/api/v1/foods/statistics` | Statistik katalog |
| POST | `/api/v1/recommendations/content-based` | Rekomendasi CBF prototipe |
| POST | `/api/v1/recommendations/hybrid` | Endpoint rekomendasi utama; CBF + Random Forest |
| GET | `/api/v1/recommendation-history?session_id=<UUID>&limit=10` | Riwayat anonim per sesi kiosk |
| DELETE | `/api/v1/recommendation-history?session_id=<UUID>` | Hapus riwayat sesi; jangan panggil dari halaman publik tanpa otorisasi aplikasi |

Seluruh endpoint API v1 di atas dilindungi key ketika `APP_ENV=production`. `/health`, `/ready`, docs, dan OpenAPI dikecualikan agar health-check serta eksplorasi kontrak berjalan; responsnya tidak memuat data survei.

## Referensi dan request

Panggil `GET /api/v1/reference-data` terlebih dahulu; gunakan ID dari respons aktual (jangan hard-code ID jika pilihan dari endpoint dapat dimuat dinamis). Request hybrid memakai schema yang sama dengan CBF:

```json
{
  "target_kalori_id": 1,
  "prioritas_id": 1,
  "status_alergi": false,
  "alergen_ids": []
}
```

Contoh dengan lebih dari satu alergen:

```json
{
  "target_kalori_id": 2,
  "prioritas_id": 4,
  "status_alergi": true,
  "alergen_ids": [1, 2]
}
```

ID di atas hanya contoh format; validitas ID harus ditentukan dari `/reference-data`. Jika `status_alergi=false`, daftar alergen harus kosong. Jika true, pilih satu atau lebih ID. Bentuk tidak konsisten ditolak oleh validasi request.

## Response hybrid

Respons sukses mengikuti `HasilHybridResponse`; endpoint mengembalikan maksimal tiga menu yang sudah lolos filter dan diurutkan berdasarkan `skor_hybrid` menurun. `jumlah_kandidat` adalah jumlah item yang dikembalikan (0–3), bukan jumlah seluruh kandidat sebelum Top 3. Setiap kandidat memuat ID/nama, deskripsi/berat porsi, kalori, protein, karbohidrat, lemak, serta `skor_content_based`, `skor_ml`, dan `skor_hybrid` pada skala 0–100. Metadata respons juga mengidentifikasi `versi_model`, `versi_dataset`, `metode_digunakan`, dan `fallback_digunakan`. Dalam fallback CBF eksplisit, `skor_ml` bernilai `null`, `skor_hybrid` memuat skor CBF yang dipakai untuk urutan fallback, dan metadata menyebut `content_based_fallback`.

Contoh historis di bawah merekam model legacy `pd11-r2-cleanup-003`, bukan kandidat demo Phase 8. Profile runtime harus dibaca dari metadata response; default konfigurasi tetap legacy, sedangkan Phase 8 menjalankan kandidat run 002 hanya pada proses uji terisolasi. Untuk langkah Laravel yang diperbarui, lihat [FRONTEND_LARAVEL_INTEGRATION.md](./FRONTEND_LARAVEL_INTEGRATION.md).

Contoh sukses aktual historis dari smoke test lokal (request `target_kalori_id=1`, `prioritas_id=1`, tanpa alergi):

```json
{
  "mode": "hybrid_eksploratif",
  "versi_model": "Random Forest:pd11-r2-cleanup-003",
  "versi_dataset": "food-v2-demo-PD11-R2",
  "metode_digunakan": "hybrid",
  "fallback_digunakan": false,
  "alpha": 0.5,
  "jumlah_kandidat": 3,
  "kandidat": [
    {"id_makanan": 10, "nama_makanan": "Ayam Bakar Taliwang", "deskripsi_porsi": "1 potong (paha/dada besar) (tanpa nasi)", "berat_porsi_gram": null, "kalori": "342.00", "protein": "27.00", "karbohidrat": "4.00", "lemak": "22.00", "skor_content_based": 93.0, "skor_ml": 63.8314058219675, "skor_hybrid": 78.41570291098375},
    {"id_makanan": 11, "nama_makanan": "Ayam Goreng", "deskripsi_porsi": "1 potong (±85 g daging + kulit, tanpa tulang) (tanpa nasi)", "berat_porsi_gram": null, "kalori": "221.00", "protein": "15.00", "karbohidrat": "0.00", "lemak": "16.50", "skor_content_based": 89.81381600740659, "skor_ml": 63.11441289550422, "skor_hybrid": 76.4641144514554},
    {"id_makanan": 5, "nama_makanan": "Soto Ayam Bening", "deskripsi_porsi": "1 porsi (400 g)", "berat_porsi_gram": "400.00", "kalori": "250.00", "protein": "18.00", "karbohidrat": "15.00", "lemak": "12.00", "skor_content_based": 92.42916174734356, "skor_ml": 58.82590748669869, "skor_hybrid": 75.62753461702113}
  ],
  "pesan_kosong": null,
  "peringatan": "Hybrid memakai artefak ML eksploratif, bukan model produksi; skor bukan probabilitas, saran medis, atau jaminan keamanan alergi."
}
```

```json
{
  "mode": "hybrid_eksploratif",
  "versi_model": "Random Forest:pd11-r2-cleanup-003",
  "versi_dataset": "food-v2-demo-PD11-R2",
  "metode_digunakan": "hybrid",
  "fallback_digunakan": false,
  "alpha": 0.5,
  "jumlah_kandidat": 0,
  "kandidat": [],
  "pesan_kosong": "Tidak ada kandidat yang lolos filter alergi dan validasi gizi.",
  "peringatan": "Hybrid memakai artefak ML eksploratif, bukan model produksi; skor bukan probabilitas, saran medis, atau jaminan keamanan alergi."
}
```

Blok ini menunjukkan bentuk respons kosong valid yang dibangun oleh service; nilai `jumlah_kandidat` dan pesan aktual bergantung pada kandidat yang tersisa. Hasil kosong adalah HTTP 200, bukan kegagalan API. Skor akhir merupakan gabungan 50:50, bukan confidence/probabilitas. Tim UI cukup menampilkan skor `skor_hybrid` sebagai “Skor Kesesuaian”; jangan menghitung CBF, inferensi Random Forest, atau hybrid ulang di klien.

## Status dan error

| HTTP | Makna |
|---|---|
| 200 | Sukses, termasuk daftar kandidat kosong |
| 401 | Key deployment hilang/tidak valid |
| 400 | ID referensi yang dikirim tidak ditemukan pada DB |
| 422 | Bentuk/validasi payload tidak sesuai |
| 503 | Database atau artefak/inferensi model tidak siap |
| 500 | Kesalahan internal validasi/perhitungan skor |

`GET /ready` dapat mengembalikan 503 ketika DB tidak terhubung. `GET /health` hanya memastikan proses aplikasi hidup. Detail stack trace tidak dikirimkan sebagai respons API.

## Contoh cURL

```bash
curl -sS '<BASE_URL>/api/v1/reference-data' \
  -H 'X-API-Key: <API_KEY>'

curl -sS -X POST '<BASE_URL>/api/v1/recommendations/hybrid' \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: <API_KEY>' \
  --data '{"target_kalori_id":1,"prioritas_id":1,"status_alergi":false,"alergen_ids":[]}'
```

## Contoh JavaScript server-side

Panggilan ini harus berlangsung dari Laravel/server. Jangan mengirim secret melalui JavaScript yang dikirim ke browser.

```javascript
const response = await fetch(`${baseUrl}/api/v1/recommendations/hybrid`, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    "X-API-Key": apiKey,
  },
  body: JSON.stringify({
    target_kalori_id: 1,
    prioritas_id: 1,
    status_alergi: false,
    alergen_ids: [],
  }),
});
const result = await response.json();
```

## CORS dan keterbatasan prototipe

Set `ALLOWED_ORIGINS` sebagai daftar origin UI yang tepat, dipisah koma. CORS hanya mengatur akses browser; token server-side tetap diperlukan untuk autentikasi. Daftar alergen database tidak membuktikan resep atau keamanan silang-kontaminasi. Random Forest dan skor hybrid masih eksploratif dan tidak boleh dipromosikan sebagai saran klinis/keamanan pangan.

Mode demo harus memakai service dan file database terpisah dari production/development. Jangan menandai atau menyebut relasi alergen demo sebagai `Terverifikasi`; pesan peringatan response menjelaskan bahwa hasil hanya untuk menguji integrasi UI.
