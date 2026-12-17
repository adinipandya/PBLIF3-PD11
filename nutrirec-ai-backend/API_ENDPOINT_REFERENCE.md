# Referensi Endpoint API NutriRec AI

Kontrak mengikuti route FastAPI dan `openapi.json`. Base URL Phase 8 `http://127.0.0.1:8799` hanya berlaku jika proses lokal masih dijalankan; pemeriksaan Phase 9 saat ini mendapati proses tersebut tidak aktif. Semua `/api/v1/*` memerlukan `X-API-Key` dalam `APP_ENV=demo`/`production`; health/docs/OpenAPI tidak.

## Endpoint

| Method / path | Fungsi dan input | Output sukses | Status penting | Penggunaan UI |
|---|---|---|---|---|
| GET `/health` | Liveness; tanpa parameter/body | status, nama aplikasi, versi, environment | 200 | Monitoring proses; tidak membuktikan DB/model siap |
| GET `/ready` | DB readiness | `status`, `database` | 200/503 | Sebelum mengirim operasi API |
| GET `/api/v1/reference-data` | Tanpa body | Array `target_kalori`, `prioritas_nutrisi`, `alergen` berisi ID dan label | 200, 401, 503 | Muat pilihan dari server; jangan hardcode ID |
| GET `/api/v1/foods` | Tanpa parameter | `{total, items[]}` termasuk nutrisi/alergen tercatat | 200, 401, 503 | Daftar katalog |
| GET `/api/v1/foods/{id_makanan}` | Path integer positif | Satu `MakananResponse` | 200, 404, 422, 401 | Detail makanan |
| GET `/api/v1/foods/statistics` | Tanpa parameter | Jumlah katalog, kelengkapan gizi, kategori, statistik status alergen | 200, 401, 503 | Dashboard/admin; bukan rekomendasi keamanan |
| POST `/api/v1/recommendations/content-based` | `PermintaanPersonalisasi` | Mode prototipe, aturan, 0–3 kandidat dan skor CB | 200, 400, 422, 503, 401 | Alternatif CBF |
| POST `/api/v1/recommendations/hybrid` | `PermintaanPersonalisasi` | Metadata model/dataset/metode/fallback, alpha, 0–3 kandidat, warning | 200, 400, 422, 503, 401, 500 | Hasil utama demo |
| GET `/api/v1/recommendation-history?session_id=<UUID>&limit=10` | UUID wajib; limit 1–50, default 10 | Sesi, jumlah, daftar item riwayat | 200, 422, 401 | Opsional; hanya untuk sesi kiosk yang dikelola server |
| DELETE `/api/v1/recommendation-history?session_id=<UUID>` | UUID wajib | `{session_id, deleted}` | 200, 422, 503, 401 | Hapus history sesi; jangan expose sebagai aksi publik tanpa kontrol aplikasi |

Header request API v1: `X-API-Key: <secret>` untuk demo/production; POST juga
memerlukan `Content-Type: application/json`. GET/DELETE history memakai query
`session_id` UUID; GET menerima `limit` integer 1–50. Semua request JSON memiliki
error envelope FastAPI `{ "detail": ... }`; jangan tampilkan internal stack.

Tidak ada endpoint terpisah untuk target/prioritas/alergen atau personalisasi: pilihan berasal dari `reference-data`, personalisasi dikirim dalam body rekomendasi. API tidak memiliki endpoint login, akun pengguna, atau klaim keamanan makanan. Demo mengikuti route yang sama, dengan kandidat model ditentukan environment; history tersedia namun bukan kebutuhan awal integrasi.

## Request personalisasi

```json
{"target_kalori_id":2,"prioritas_id":1,"status_alergi":false,"alergen_ids":[]}
```

Field: `target_kalori_id:int > 0`, `prioritas_id:int > 0`, `status_alergi:boolean`, `alergen_ids:int[]` (ID positif unik). Bila status alergi true, minimal satu ID; bila false, array harus kosong. ID harus ditemukan di reference data. Schema invalid menghasilkan 422; referensi validasi service tetapi tidak ada di DB menghasilkan 400.

Response referensi: `target_kalori[]` item berisi `id_target:int`, `nama_kategori:string`, `kalori_min:int|null`, `kalori_max:int|null`, `keterangan:string|null`; `prioritas_nutrisi[]` berisi `id_prioritas:int`, `nama_prioritas:string`, `jenis:string`, `keterangan:string|null`; `alergen[]` berisi `id_alergen:int`, `nama_alergen:string`, `kata_kunci:string`.

Response katalog: list `{total:int, items:[MakananResponse]}`. Item memiliki
`id_makanan:int`, `nama_makanan:string`, `deskripsi_porsi:string`,
`berat_porsi_gram:number|null`, `sumber_data:string`, `kelompok_kalori:string|null`,
`label_prioritas:string|null`, `versi_dataset:string`, `informasi_gizi:object|null`,
`alergen:AlergenRingkas[]`. Nutrisi memuat `kalori`, `karbohidrat`, `lemak`,
`protein` decimal; alergen memuat ID/nama/status verifikasi dan bahan penyebab
opsional. Array alergen kosong bukan bukti bebas alergen.

Contoh alergi sintetis: `{"target_kalori_id":2,"prioritas_id":1,"status_alergi":true,"alergen_ids":[1,2]}`. Ambil ID aktual dari reference endpoint.

## Hybrid response

Root: `mode:string`, `versi_model:string`, `versi_dataset:string`, `metode_digunakan:string`, `fallback_digunakan:boolean`, `alpha:number`, `jumlah_kandidat:int`, `kandidat:KandidatHybridResponse[]`, `pesan_kosong:string|null`, `peringatan:string`.

Setiap kandidat: `id_makanan:int`, `nama_makanan:string`, `deskripsi_porsi:string`, `berat_porsi_gram:number|null`, `kalori/protein/karbohidrat/lemak:decimal` (JSON umumnya terserialisasi sebagai string decimal), `skor_content_based:number`, `skor_ml:number|null`, `skor_hybrid:number`. Skor dibatasi 0–100; alpha 0–1. Fallback hanya ketika eksplisit aktif: `metode_digunakan=content_based_fallback`, flag true, `skor_ml=null`; skor hybrid fallback sama dengan skor CB. Error model tanpa fallback memberi 503. Hasil kosong adalah 200 dengan array kosong dan `pesan_kosong`.

Contoh response ringkas sintetis (skor dihilangkan karena bergantung model/katalog runtime):

```json
{
  "mode":"hybrid_eksploratif",
  "versi_model":"Random Forest:pd11-phase5-rf-exploratory-002",
  "versi_dataset":"food-v2-demo-PD11-R2",
  "metode_digunakan":"hybrid",
  "fallback_digunakan":false,
  "alpha":0.5,
  "jumlah_kandidat":0,
  "kandidat":[],
  "pesan_kosong":"Tidak ada kandidat yang lolos filter alergi dan validasi gizi.",
  "peringatan":"Mode demo: model eksploratif dan data alergen belum terverifikasi; bukan jaminan keamanan."
}
```

Fallback response memakai metadata metode `content_based_fallback`, flag true,
dan setiap `skor_ml` adalah JSON `null`. CBF response memakai
`versi_aturan`, `jumlah_kandidat` dan kandidat dengan `skor_kalori`/`skor_prioritas`
0–1 serta skor CB 0–100. Body error contoh: `{"detail":"..."}` untuk 400/401/
422/503; detail aktual berupa pesan generik atau validasi dan tidak boleh dipakai
sebagai kontrak tekstual yang tetap.

Response model/schema aktual dijabarkan di `openapi.json`. Jangan mengasumsikan kandidat selalu tepat tiga. Rating/skor bukan confidence atau bukti aman terhadap alergi. Semua status alergen katalog belum diverifikasi; mode demo dapat menampilkan item dengan peringatan, sedangkan non-demo ketat dapat menghasilkan nol hasil.
