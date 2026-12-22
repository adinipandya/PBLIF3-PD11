# Panduan Demo Lokal NutriRec AI

## Sebelum demo

- Backend lokal berjalan di `http://127.0.0.1:8000`; Swagger UI: `http://localhost:8000/docs`.
- Database yang dipakai pada sesi demonstrasi adalah SQLite development `nutrirec-ai-backend/nutrirec-dev.db`. Server dijalankan dengan URL database tersebut dan **tanpa migrasi atau import**.
- Server menggunakan `.env` lokal yang sudah tersedia; jangan tampilkan atau membagikan file itu. Pada pemeriksaan ini API v1 tidak meminta key di lingkungan development.
- Model yang dipakai endpoint hybrid adalah artefak Random Forest `random-forest-exploratory.joblib`, eksperimen `pd11-r2-cleanup-003`; tidak ada training saat request.
- Data katalog dan alergen adalah data prototipe. Daftar alergen tercatat bukan bukti keamanan medis.

## Urutan demonstrasi

1. Buka `/health` dan `/ready` untuk menunjukkan aplikasi dan database siap.
2. Buka `/docs`, tunjukkan endpoint referensi, katalog, CBF, dan Hybrid.
3. Jalankan `GET /api/v1/reference-data`: di database lokal saat pengujian tersedia 3 target kalori, 4 prioritas, dan 11 alergen.
4. Jalankan `GET /api/v1/foods` (20 menu), lalu opsional `GET /api/v1/foods/1` atau `/api/v1/foods/statistics`.
5. Jalankan beberapa payload hybrid di bawah. Bandingkan makanan dan skornya; hasil kandidat aktual dapat berubah jika DB/model berubah.
6. Tunjukkan CBF lama untuk membedakan skor CBF saja dari penggabungan Hybrid.

Di Swagger: buka kelompok endpoint → **Try it out** → tempel JSON → **Execute** → baca status dan `Response body`. Jika perlu, pakai “Authorize” hanya bila API meminta key pada konfigurasi yang sedang berjalan.

## Referensi ID dari API lokal

| Jenis | ID | Label |
|---|---:|---|
| Target kalori | 1 | Rendah |
| Target kalori | 2 | Sedang |
| Target kalori | 3 | Tinggi |
| Prioritas | 1 | Protein |
| Prioritas | 2 | Karbohidrat |
| Prioritas | 3 | Lemak |
| Prioritas | 4 | Seimbang |
| Alergen | 1 | Telur |
| Alergen | 2 | Kedelai |

ID berasal dari `GET /api/v1/reference-data`; ambil ulang dari endpoint jika katalog referensi berubah.

## Payload siap tempel

Semua contoh untuk `POST /api/v1/recommendations/hybrid`.

**Rendah + Protein, tanpa alergi**
```json
{"target_kalori_id":1,"prioritas_id":1,"status_alergi":false,"alergen_ids":[]}
```
**Sedang + Protein, tanpa alergi**
```json
{"target_kalori_id":2,"prioritas_id":1,"status_alergi":false,"alergen_ids":[]}
```
**Tinggi + Lemak, tanpa alergi**
```json
{"target_kalori_id":3,"prioritas_id":3,"status_alergi":false,"alergen_ids":[]}
```
**Seimbang**
```json
{"target_kalori_id":2,"prioritas_id":4,"status_alergi":false,"alergen_ids":[]}
```
**Alergi Telur**
```json
{"target_kalori_id":2,"prioritas_id":1,"status_alergi":true,"alergen_ids":[1]}
```
**Alergi Telur + Kedelai**
```json
{"target_kalori_id":2,"prioritas_id":1,"status_alergi":true,"alergen_ids":[1,2]}
```
**Dua hasil** — Telur, Ayam, dan Daging sapi (ID 1, 5, 6)
```json
{"target_kalori_id":2,"prioritas_id":1,"status_alergi":true,"alergen_ids":[1,5,6]}
```
**Satu hasil** — Telur, Ayam, Daging sapi, dan Ikan (ID 1, 5, 6, 8)
```json
{"target_kalori_id":2,"prioritas_id":1,"status_alergi":true,"alergen_ids":[1,5,6,8]}
```
**Nol hasil** — semua 11 ID alergen; hanya untuk menunjukkan kondisi kosong, bukan pengaturan alergi nyata
```json
{"target_kalori_id":2,"prioritas_id":1,"status_alergi":true,"alergen_ids":[1,2,3,4,5,6,7,8,9,10,11]}
```
**ID target tidak valid (menghasilkan HTTP 400)**
```json
{"target_kalori_id":999,"prioritas_id":1,"status_alergi":false,"alergen_ids":[]}
```

## Hasil aktual saat panduan ini dibuat

Semua hasil hybrid yang valid merespons HTTP 200, memakai `alpha=0.5`, dan mengembalikan maksimal tiga makanan. Skor ditulis dua desimal.

| Skenario | Jumlah | Urutan makanan (skor_hybrid) |
|---|---:|---|
| Rendah + Protein | 3 | Ayam Bakar Taliwang (78.42), Ayam Goreng (76.46), Soto Ayam Bening (75.63) |
| Sedang + Protein | 3 | Ayam Bakar Taliwang (91.75), Rawon Daging Sapi (80.80), Ayam Geprek (80.57) |
| Tinggi + Lemak | 3 | Ayam Geprek (78.45), Nasi Padang Ayam Pop (70.14), Ayam Bakar Taliwang (66.57) |
| Seimbang | 3 | Ayam Bakar Taliwang (87.37), Nasi Goreng (87.27), Rawon Daging Sapi (87.21) |
| Telur | 3 | Ayam Bakar Taliwang (86.45), Dendeng Balado Basah (78.48), Soto Ayam Bening (73.69) |
| Telur + Kedelai | 3 | Dendeng Balado Basah (78.48), Soto Ayam Bening (73.69), Pecel Lele (72.65) |
| Dua hasil | 2 | Pecel Lele (77.20), Sayur Sop (38.04) |
| Satu hasil | 1 | Pecel Lele (70.49) |
| Nol hasil | 0 | `kandidat: []`; pesan kandidat kosong tersedia |
| Target ID 999 | — | HTTP 400, detail: ID target kalori tidak ditemukan |

Kandidat aktual dan nilai skor dihitung dari DB development, CBF, dan model tersimpan pada sesi pemeriksaan ini; jangan janjikan angka akan tetap sama setelah perubahan data/artefak.

## Alur dan algoritma (berdasarkan implementasi)

1. Request divalidasi oleh `PermintaanPersonalisasi` di `app/schemas/personalisasi.py`; endpoint Hybrid berada pada `app/api/v1/hybrid.py`.
2. `rekomendasi_hybrid` di `app/services/hybrid_service.py` meminta kandidat ke `urutkan_katalog_kandidat` di `app/services/makanan_service.py`. Service mengambil makanan dan nutrisi dari SQLAlchemy/database, membuang data gizi tidak valid dan menu yang dikecualikan, lalu menerapkan filter alergi berdasarkan daftar alergen tercatat serta status verifikasinya. Environment development bukan mode demo.
3. CBF menghitung skor kalori menurut kategori target dan skor prioritas makro dengan normalisasi katalog; skor gabungan CBF adalah 0–100. Rumus aturan bersama ada di `app/core/recommendation_rules.py` (`calorie_score`, `min_max_scores`, `combined_score`). Di Hybrid, prioritas Seimbang bermakna tidak ada makro khusus dan komponen CBF memakai kecocokan kalori saja; endpoint CBF lama memiliki acuan seimbang legacy 15/55/30.
4. `input_features` dan `class_probabilities` di `scripts/demo_ml_exploratory.py` membentuk fitur sesuai schema, lalu model joblib aktif memprediksi rating 1–4. Hybrid menggunakan probabilitas kelas untuk rating ekspektasi `E[r]=Σ r·p(r)` dan skor ML `100·(E[r]−1)/3`.
5. Skor akhir `skor_hybrid = 0.5·skor_content_based + 0.5·skor_ml`. `rekomendasi_hybrid` mengurutkan skor turun (ID makanan sebagai tie-breaker) dan mengembalikan maksimum tiga kandidat. Tidak ada ambang minimal 50.
6. Response menyediakan komponen `skor_content_based`, `skor_ml`, `skor_hybrid`, nutrisi, model, serta peringatan eksploratif. Nilai ini adalah skor pemeringkatan, bukan probabilitas.

## Pertanyaan dosen yang mungkin muncul

- **Apa yang membuatnya hybrid?** Skor kecocokan berbasis atribut makanan digabung dengan skor prediksi RF, bobot masing-masing 50%.
- **Apakah skor 50 ambang rekomendasi?** Tidak. Kandidat yang lolos filter dirangking; maksimal tiga teratas dipilih tanpa threshold 50.
- **Apakah model siap produksi?** Belum. RF masih eksploratif dan evaluasi dataset belum membuktikan kualitas produksi.
- **Apakah hasil alergi menjamin aman?** Tidak. Filter hanya mencocokkan informasi yang tercatat; status/verifikasi sumber belum cukup untuk jaminan medis.
- **Kenapa hasil bisa kosong?** Seluruh menu dapat tersisih oleh filter alergi atau validasi data gizi; endpoint sukses mengembalikan daftar kosong.
- **Kenapa memakai SQLite?** Ini database development lokal yang dipakai demo; deployment dan produksi memerlukan konfigurasi serta validasi tersendiri.

## Troubleshooting demo

- Jika server mati, jalankan dari folder `nutrirec-ai-backend` dengan virtualenv proyek: `./.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` dan pastikan `DATABASE_URL` menunjuk DB development yang tersedia. Jangan jalankan migrasi/import untuk memperbaiki demo tanpa persetujuan.
- Jika port sudah dipakai, periksa proses pemilik port sebelum menghentikan apa pun; jangan membunuh proses yang tidak diketahui.
- HTTP 400 biasanya ID referensi tidak dikenal; ambil ID dari reference-data. HTTP 422 biasanya payload schema/alergi tidak konsisten. HTTP 503 mengindikasikan DB/model tidak siap.
- Jika `/ready` gagal, periksa konfigurasi DB lokal tanpa menampilkan `.env`. Jika model gagal dimuat, jangan menggantinya dengan dummy; gunakan log lokal dan pulihkan artefak aktif yang benar.
- Docker demo terpisah pada port 8766 adalah cadangan demonstrasi; jangan campur DB volume demo dengan database development.
