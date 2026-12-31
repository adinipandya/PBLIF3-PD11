# Handover API NutriRec AI untuk tim UI

## 1. Tujuan dan lingkungan

NutriRec AI adalah demo akademik: Laravel menjadi API proxy browser, FastAPI melayani data katalog dan rekomendasi, Hybrid Engine menggabungkan Content-Based Filtering (CBF) dengan Random Forest. API key hanya berada di konfigurasi server Laravel. Browser **jangan** mengakses FastAPI langsung.

- Production API: `https://nutrirec-ai-hybrid-api-production.up.railway.app`
- Swagger: `/docs` · ReDoc: `/redoc` · OpenAPI JSON: `/openapi.json`
- Liveness: `/health` · Readiness database: `/ready`
- OpenAPI aktual diperiksa dengan GET read-only; daftar rute cocok dengan snapshot `openapi.json` pada tanggal handover.
- Implementasi Laravel yang diperiksa: `laravel/routes/web.php`, `AiApiController`, `config/services.php` dan `resources/js/app.js`.

## 2. Arsitektur dan route yang benar-benar tersedia

```text
Browser tanpa secret → Laravel same-origin proxy → FastAPI Railway → Hybrid Engine → MySQL
```

**Proxy JSON Laravel yang tersedia untuk browser:**

| Method | URL Laravel | Penerusan FastAPI |
|---|---|---|
| GET | `/ai/reference-data` | `GET /api/v1/reference-data` |
| POST | `/ai/recommendations/hybrid` | `POST /api/v1/recommendations/hybrid` |

Kedua route didefinisikan pada `laravel/routes/web.php`. POST tunduk pada CSRF Laravel. **Proxy Laravel untuk foods, statistics, detail makanan dan CBF tidak tersedia.** UI jangan menganggap route itu ada. Perlu permintaan pekerjaan terpisah bila diperlukan.

Laravel menambahkan `X-API-Key` dari konfigurasi server, tidak meneruskan redirect, menggunakan connect timeout 5 detik dan timeout keseluruhan 30 detik. Kegagalan koneksi atau upstream menjadi 503; input tidak valid 422; respons upstream lain yang tidak sukses umumnya 502. Respons rekomendasi yang bentuknya tidak valid menjadi 502. Body error Laravel: `{"message":"..."}`. Teks aman dan generik; jangan bergantung pada pesan literal. Timeout `AbortController` browser saat ini 30 detik.

## 3. FastAPI endpoint aktual

| Method dan path | Auth | Fungsi |
|---|---|---|
| GET `/api/v1/reference-data` | `X-API-Key` | Target kalori, prioritas dan pilihan alergen untuk UI |
| POST `/api/v1/recommendations/hybrid` | `X-API-Key` | CBF dan Random Forest eksploratif; gunakan untuk hasil Hybrid |
| POST `/api/v1/recommendations/content-based` | `X-API-Key` | Endpoint rekomendasi CBF |
| GET `/api/v1/foods` | `X-API-Key` | Daftar katalog lengkap |
| GET `/api/v1/foods/{id_makanan}` | `X-API-Key` | Detail satu makanan; parameter integer path wajib |
| GET `/api/v1/foods/statistics` | `X-API-Key` | Statistik katalog |
| GET `/health` | Publik | Status proses; bukan bukti DB siap |
| GET `/ready` | Publik | Readiness dan koneksi DB |

Delapan path di atas berasal dari OpenAPI production. Endpoint riwayat rekomendasi tidak terdaftar. Kecuali dua route proxy Laravel di atas, endpoint tabel adalah **FastAPI langsung** dan memerlukan server tepercaya. Jangan mengatasi proxy yang belum ada dengan menaruh API key di browser.

## 4. Request rekomendasi

`POST /api/v1/recommendations/hybrid` dan `POST /api/v1/recommendations/content-based` menerima schema `PermintaanPersonalisasi` yang sama:

```json
{
  "target_kalori_id": 2,
  "prioritas_id": 1,
  "status_alergi": false,
  "alergen_ids": []
}
```

- `target_kalori_id`: integer > 0 dari `reference-data`.
- `prioritas_id`: integer > 0 dari `reference-data`.
- `status_alergi`: boolean; menyatakan ada atau tidak ada alergi.
- `alergen_ids`: array ID integer unik > 0. Wajib tidak kosong bila `status_alergi=true`; wajib `[]` bila false. ID referensi positif yang tidak dikenal tetap ditolak sebagai kategori tidak berlaku.
- Field `alergen_ids` adalah opsional di schema FastAPI bila tidak dikirim, tetapi UI dan proxy sebaiknya **selalu** mengirimnya eksplisit. Laravel mensyaratkan field hadir.

Contoh untuk alergi: `{"target_kalori_id":2,"prioritas_id":1,"status_alergi":true,"alergen_ids":[1]}`. ID harus berasal dari API, bukan indeks tampilan atau asumsi kode.

## 5. Response rekomendasi dan ranking

Template bentuk Hybrid berikut **bukan response aktual dan tidak siap dikirim**. Nilai `<...>` placeholder; gunakan tipe schema dan nilai response runtime. Jangan jadikan placeholder skor sebagai nilai makanan:

```json
{
  "mode": "<mode runtime>",
  "versi_model": "<string runtime>",
  "versi_dataset": "<string runtime>",
  "metode_digunakan": "<hybrid atau content_based_fallback>",
  "fallback_digunakan": "<boolean>",
  "alpha": "<number 0..1>",
  "jumlah_kandidat": "<integer 0..3>",
  "kandidat": ["<objek kandidat mengikuti schema KandidatHybridResponse>"],
  "pesan_kosong": "<string atau null>",
  "peringatan": "<string runtime>"
}
```

Nilai `0` pada ilustrasi adalah placeholder bentuk JSON, **bukan** skor makanan. Gunakan angka API apa adanya. Ranking adalah urutan `kandidat` dari server; jangan sortir ulang kecuali kontrak berubah. `alpha` adalah bobot CBF dalam formula terkonfigurasi `alpha × skor_content_based + (1−alpha) × skor_ml`. Production saat handover memakai alpha `0.5`. Kartu hybrid penuh harus memiliki `metode_digunakan="hybrid"`, `fallback_digunakan=false`, dan `skor_ml` numerik. Bila fallback eksplisit aktif: `metode_digunakan="content_based_fallback"`, `fallback_digunakan=true`, `skor_ml=null`; sebut label CBF fallback, jangan tampilkan seolah Hybrid penuh.

Skor 0–100 adalah skor ranking demo akademik, bukan probabilitas, mutu klinis atau jaminan aman.

## 6. Katalog dan metadata alergen

Schema foods memuat `id_makanan`, nama, deskripsi porsi, berat opsional, sumber, kelompok kalori, label prioritas, versi dataset, informasi gizi dan array `alergen`. Ringkasan tiap alergen memuat ID, nama, `status_verifikasi`, bahan penyebab opsional serta field sumber audit 0008: `status_sumber`, `sumber_katalog`, `url_sumber_katalog`, `tanggal_telaah_sumber`, `catatan_sumber`.

Status sumber adalah provenance sekunder. Status itu **bukan verifikasi ahli** dan tidak mengubah status persetujuan keamanan. Saat pengujian Phase 20D terdapat 20 tag eksplisit, 13 nama/uraian dan 19 belum pasti; seluruh 52 relasi belum diverifikasi ahli. Nilai relasi kosong bukan bukti bebas alergen; kontaminasi silang juga tidak dapat dikesampingkan. Tampilkan `peringatan` API dan batasan ini tanpa menyatakan makanan aman. Filter backend yang konservatif dapat menghasilkan daftar kosong.

## 7. Loading, kosong dan error

1. Tampilkan loading selama fetch referensi dan rekomendasi berlangsung; nonaktifkan submit ganda.
2. Untuk HTTP sukses dengan `jumlah_kandidat=0` atau `kandidat=[]`, tampilkan `pesan_kosong`, `peringatan`, pilihan pengguna dan tombol ulang. Jangan membuat rekomendasi sendiri.
3. Tangani 400/422 sebagai input atau referensi yang perlu diperiksa. 401 pada akses server langsung berarti secret salah/hilang; jangan meminta secret dari pengguna. 502 berarti upstream atau schema tak sesuai. 503 berarti upstream, DB atau konfigurasi sementara tidak tersedia; pertahankan pilihan dan sediakan coba lagi.
4. Laravel mengembalikan `message`; FastAPI 422 biasanya mengembalikan `detail` berupa daftar validation error. Jangan parse `detail` sebagai string saja.
5. Jangan log API key, request sensitif, header atau seluruh body pengguna. `GET /health` tidak menggantikan `/ready`.

## 8. Contoh integrasi UI: hanya route Laravel yang tersedia

```js
const proxy = '/ai'; // same origin dengan Laravel; bukan URL FastAPI.
const state = { loading: false, error: null, result: null };

async function recommend(selection) {
  state.loading = true;
  state.error = null;
  render(state);
  try {
    const response = await fetch(`${proxy}/recommendations/hybrid`, {
      method: 'POST',
      credentials: 'same-origin',
      headers: {
        'Accept': 'application/json',
        'Content-Type': 'application/json',
        'X-CSRF-TOKEN': document.querySelector('meta[name="csrf-token"]').content,
      },
      body: JSON.stringify({
        target_kalori_id: Number(selection.targetId),
        prioritas_id: Number(selection.priorityId),
        status_alergi: selection.hasAllergy,
        alergen_ids: selection.hasAllergy ? selection.allergenIds.map(Number) : [],
      }),
    });
    const body = await response.json().catch(() => null);
    if (!response.ok) throw new Error(body?.message || `Permintaan gagal (HTTP ${response.status}).`);
    state.result = body;
    render(state);
  } catch (error) {
    state.error = error.message;
    render(state);
  } finally {
    state.loading = false;
    render(state);
  }
}

function renderRecommendation(result) {
  if (!result.kandidat?.length) {
    showEmpty(result.pesan_kosong, result.peringatan);
    return;
  }
  showWarning(result.peringatan);
  result.kandidat.forEach((food, index) => showCard({
    rank: index + 1,
    name: food.nama_makanan,
    scoreLabel: result.fallback_digunakan ? 'CBF Score (fallback)' : 'Score Hybrid',
    score: result.fallback_digunakan ? food.skor_content_based : food.skor_hybrid,
    nutrition: { kalori: food.kalori, protein: food.protein,
      karbohidrat: food.karbohidrat, lemak: food.lemak },
  }));
}
```

`showEmpty`, `showWarning`, `showCard` dan `render` pada contoh adalah fungsi presentasi milik aplikasi UI, **bukan** API/route yang ditambahkan. UI Laravel saat ini memperoleh referensi melalui `GET /ai/reference-data`; belum ada proxy Laravel untuk GET foods/detail/statistics atau POST CBF.

## 9. Authentication

Endpoint FastAPI terlindungi memakai `X-API-Key`. Laravel mengambil key dari `services.nutrirec_ai.access_token`, dikonfigurasi melalui `NUTRIREC_AI_API_ACCESS_TOKEN` pada environment server. Jangan letakkan di JavaScript, HTML/Blade, `VITE_*`, URL, log, Git, screenshot atau Postman environment. Browser hanya memanggil same-origin `/ai/...`; proteksi CSRF untuk POST tetap aktif.

Postman digunakan oleh operator tepercaya langsung ke FastAPI. Environment template memiliki `base_url` production dan `api_key` kosong. Isi key lokal secara privat hanya jika diizinkan; jangan ekspor environment terisi. Protected endpoint sengaja **tidak diuji fungsional tanpa credential** pada persiapan handover ini.

## 10. Checklist integrasi

- [ ] Ambil pilihan dan ID aktual dari Laravel `GET /ai/reference-data`.
- [ ] Simpan pilihan selama alur; kirim empat field body lengkap dan konsisten.
- [ ] POST ke Laravel `/ai/recommendations/hybrid` dengan CSRF, bukan ke API Railway.
- [ ] Tampilkan loading, error, empty, `peringatan` dan rank.
- [ ] Skor dan nutrisi diambil dari response; label fallback sesuai mode aktual.
- [ ] Informasikan data alergen sekunder, 19 sumber belum pasti dan 52 relasi belum diverifikasi ahli.
- [ ] Uji URL lokal/production yang disepakati, sesi dan akses hasil kosong.
- [ ] Jangan menyimpulkan keamanan dari kandidat, skor atau relasi kosong.

## 11. Jangan dilakukan

Jangan hardcode ID, endpoint yang belum diproksi, hasil, skor atau status ahli. Jangan mengirim key dari browser. Jangan melewati validasi, CSRF atau filter alergi agar UI mendapat hasil. Jangan menampilkan fallback sebagai RF. Jangan menambahkan riwayat rekomendasi atau mengirim data kesehatan yang tidak dibutuhkan. Jangan mengklaim saran klinis atau keamanan makanan.

## Referensi

Lihat [OpenAPI](openapi.json), [endpoint](API_ENDPOINT_REFERENCE.md), [contoh integrasi](API_INTEGRATION_GUIDE.md), [autentikasi](AUTHENTICATION_GUIDE.md), [arsitektur/skema 0008](ARCHITECTURE.md), [error](ERROR_CODES.md), [model](MODEL_CARD.md), [dataset](DATASET_INFORMATION.md), [koleksi](NutriRec_AI_API.postman_collection.json), [environment kosong](NutriRec_AI_Hybrid.postman_environment.json) dan [hasil API live](LIVE_API_TEST_REPORT.md).
