# NutriRec AI Backend

Phase 21: dokumentasi khusus UI, proxy Laravel aktual, kontrak OpenAPI production, koleksi/environment Postman dan contoh integrasi tersedia di [paket handover](docs/api-handover/UI_TEAM_HANDOFF.md). Browser hanya memiliki proxy Laravel `/ai/reference-data` dan `/ai/recommendations/hybrid`; API key tetap server-side. Protected production requests sengaja tidak diuji saat penyusunan dokumen.

QA Hybrid: dari direktori backend jalankan `python3 scripts/qa_hybrid_docker.py` dengan Docker lokal aktif. Skrip membangun konteks sementara dari Dockerfile, kode, konfigurasi dan migration checkout ini. Folder saudara `NutriRec-AI-Railway-Hybrid` hanya memasok `deployment/catalog/{DatasetMakanan.csv,Dataset_makanan.xlsx}`, `deployment/hybrid/model_bundle/` dan `nutrirec-ai-backend/docs/NutriRec_Audit_52.csv`. Gunakan hanya bundle tepercaya. Jangan unggah checkout penelitian: aturan ignore root sengaja memblokir artefak privat. Untuk Railway gunakan konteks runtime privat yang sudah disetujui dan cocokkan isinya dengan checkout yang diuji.

QA membuat MySQL terpisah, menguji migrasi, audit sumber, autentikasi, inferensi, restart dan idempotensi, lalu membersihkan resource sementara. `QA_INTERACTIVE=1` membuka API di loopback sampai Enter ditekan. [Panduan rilis, pemulihan dan Git](docs/DEPLOYMENT_READINESS_REPORT.md).

[Validasi sistem lokal](docs/FINAL_SYSTEM_VALIDATION_REPORT.md) · [Katalog 42/52](docs/DATASET_RECONCILIATION_REPORT.md) · [Panduan rilis](docs/DEPLOYMENT_READINESS_REPORT.md)

Demo PBL menggunakan profil `phase5_run_002`, `APP_ENV=demo`, `DEMO_MODE=true`, basis data demo terpisah dan autentikasi server. Mode development bukan pengganti demo: katalog tanpa bukti verifikasi dapat menghasilkan nol kandidat. Revisi `0008` menambahkan metadata sumber NutriNusa, bukan persetujuan ahli. Impor audit terpisah dari startup.

Backend API **Sistem Personalisasi Nutrisi Berbasis AI** untuk mesin penjual makanan panas
otomatis (kiosk vending machine).

Aplikasi ini dibangun dengan **FastAPI**, **SQLAlchemy 2.0**, dan **Alembic**. Konfigurasi lokal dapat memakai SQLite; lingkungan lain mengikuti `DATABASE_URL`.

---

## 1. Deskripsi Singkat

NutriRec AI menerima kebutuhan nutrisi pengguna (target kalori, prioritas nutrisi, alergi)
melalui Kiosk/Web UI, lalu menghasilkan rekomendasi menu makanan beserta informasi nutrisi.

Alur API rekomendasi hybrid yang berjalan saat ini:

1. Pengguna menginput kebutuhan melalui Kiosk/Web UI.
2. Sistem menyaring makanan berdasarkan alergi (menu yang status datanya belum terverifikasi tidak diloloskan untuk pengguna dengan alergi).
3. Sistem menghitung skor Content-Based Filtering dari target kalori dan prioritas nutrisi.
4. Random Forest tersimpan memprediksi rating 1–4 dari profil pengguna dan data gizi menu.
5. Sistem menggabungkan skor CBF dan ML dengan bobot 50:50, lalu mengembalikan maksimal **Top 3** beserta nutrisi dan komponen skornya.

Endpoint hybrid memilih model sesuai konfigurasi: default tetap artefak legacy `pd11-r2-cleanup-003`; kandidat `pd11-phase5-rf-exploratory-002` hanya opt-in untuk pengujian demo lokal terisolasi. Kandidat Phase 5 tidak aktif secara default dan manifest melarang commit/upload. Keduanya eksploratif, bukan validasi produksi. Response hybrid mengidentifikasi model, versi katalog, metode, dan status fallback.

Untuk kontrak final endpoint dan integrasi Laravel server-side, lihat [API_ENDPOINT_REFERENCE.md](./API_ENDPOINT_REFERENCE.md) dan [FRONTEND_LARAVEL_INTEGRATION.md](./FRONTEND_LARAVEL_INTEGRATION.md). API demo Phase 8 terakhir diuji pada `http://127.0.0.1:8799`; proses demo dapat berhenti dan URL itu bukan endpoint eksternal permanen.

---

## Menjalankan seluruh aplikasi lokal

Gunakan dua terminal. Backend memerlukan database MySQL yang telah berisi tabel, data referensi, dan menu; lihat bagian **12.1. Menjalankan NutriRec secara lokal** untuk urutan setup yang aman. Setelah API hidup dan endpoint `/api/v1/reference-data` berhasil:

1. Di direktori `laravel`, jalankan `composer install` dan `npm ci`.
2. Salin `.env.example` menjadi `.env` hanya jika `.env` belum ada. Buat `APP_KEY` untuk instalasi baru dengan `php artisan key:generate`; atur `VITE_NUTRIREC_API_URL=http://127.0.0.1:8000`.
3. Jalankan `npm run build`, lalu `php artisan serve --host=127.0.0.1 --port=8001`.
4. Buka `http://127.0.0.1:8001/` dan jalankan alur pilih kalori, prioritas, alergi, lalu lihat hasil.

Nilai `.env.example` memakai session/cache file dan queue sync, sehingga tidak perlu tabel session/cache/queue Laravel untuk demo. Jika Anda sudah memiliki `.env`, periksa nilainya sendiri; file tersebut tidak ditimpa. API harus tetap berjalan di port 8000 dan mengizinkan origin web Laravel pada port 8001. Perubahan `VITE_NUTRIREC_API_URL` memerlukan rebuild aset. Uji frontend dengan `node --test tests/integration.test.js`; uji backend dengan `.venv/bin/python -m pytest -q` dari direktori backend.

## Demo CLI content-based tanpa FastAPI/Laravel

Dari direktori `nutrirec-ai-backend` jalankan:

```bash
.venv/bin/python scripts/demo_content_based.py \\
  --dataset ../data/Dataset_makanan.xlsx \\
  --target-kalori Sedang --prioritas Protein \\
  --status-alergi tidak

.venv/bin/python scripts/demo_content_based.py \\
  --dataset ../data/Dataset_makanan.xlsx \\
  --target-kalori Rendah --prioritas Seimbang \\
  --status-alergi memiliki --alergen-ids 1 2 \\
  --output-json /tmp/nutrirec-demo.json
```

Skrip membutuhkan dependensi backend yang tercantum di `requirements.txt` (termasuk `openpyxl`, SQLAlchemy, dan driver aplikasi), namun membaca file katalog lokal dan tidak menghubungi database. Excel memakai sheet `Dataset` dan kolom yang sama dengan `scripts/import_dataset.py`; CSV harus memiliki header `NO,NAMA,KALORI,KARBO,LEMAK,PROTEIN,PORSI,ALERGEN,STATUS AL.`. Pemetaan token alergen eksplisit menggunakan `PETA_ALERGEN`/`parse_alergen_tercatat` yang sama dengan proses impor; ID alergen demo ditetapkan eksplisit sesuai referensi model (1–11), bukan berdasarkan nomor baris. Jika token tidak dikenal, skrip mengembalikan error, bukan menebak.

CLI memakai aturan bersama `app/core/recommendation_rules.py` dan mesin layanan `filter_dan_rekomendasikan` yang sama dengan API. API tetap memerlukan database yang telah disiapkan; Laravel hanya antarmuka yang memanggil API dan tidak menjalankan perhitungan rekomendasi lokal. CLI membentuk katalog sementara di memori dari file, tidak menulis database atau hasil pengguna kecuali `--output-json` diminta. Satu-satunya katalog demo aktif adalah `../data/Dataset_makanan.xlsx` (food-v2-demo-PD11-R2). Sheet `Dataset` mempertahankan catatan alergen secara konservatif dan berstatus `Belum diverifikasi`; delapan usulan tetap dicatat pada sheet `Review Alergen`. Katalog ini bukan jaminan keamanan medis.

## Audit dataset dengan Pandas (read-only)

Audit katalog Excel dan survei tanpa mengubah sumber:

```bash
.venv/bin/python scripts/audit_dataset_pandas.py
```

Untuk audit katalog aktif gunakan `../data/Dataset_makanan.xlsx`; snapshot survei-v001 dan katalog pembanding historis berada di arsip privat. Gunakan `--output-dir <direktori-baru>` untuk menulis `audit_report.json`; direktori yang sudah ada ditolak. Skrip memakai aturan header, mapping survei, dan parser rating proyek; nilai kosong tidak diisi, dan relasi alergen kosong tidak ditafsirkan sebagai bebas alergen.

## Demo interaktif offline

Dari direktori `nutrirec-ai-backend`, jalankan:

```bash
.venv/bin/python scripts/demo_interaktif.py
```

CLI memakai path dataset/model relatif terhadap file skrip, menerima pilihan alergen multi-ID dari referensi CLI proyek, dan tidak menyimpan input atau hasil. Hybrid memakai model tersimpan dengan alpha 0,5 dan tetap eksploratif. Pada mode hybrid, Seimbang mengikuti arti survei legacy (tanpa prioritas makro); komponen content-based hanya memakai kecocokan kalori, sedangkan kategori model tetap dikirim sebagai `Seimbang (tidak ada prioritas khusus)`. Endpoint Content-based lama tetap memakai rumus acuannya sendiri.

## Skor rekomendasi content-based prototipe

Aturan kanonis berada di `app/core/recommendation_rules.py`; kategori kalori saat impor dan skor runtime memakai fungsi di modul yang sama. Kategori per porsi bersifat tunggal: Rendah `<300`, Sedang `300–500` inklusif, Tinggi `>500` kkal. Ini label pilihan, bukan filter kandidat.

Skor kalori kontinu:
- Rendah: `max(0, 1 - max(0, C - 300) / 300)`.
- Sedang: `max(0, 1 - max(0, 300 - C, C - 500) / 200)`.
- Tinggi: `max(0, 1 - max(0, 500 - C) / 200)`.

Energi makro `E = 4P + 4K + 9L`; proporsi `p`, `k`, `l` dihitung dari energi tersebut tanpa memaksa kalori sumber menyamai energi makro. Untuk Protein/Karbohidrat/Lemak, skor nutrisi adalah normalisasi min-max proporsi energi pada seluruh katalog dengan gizi valid, sebelum filter alergi; jika maksimum sama dengan minimum, skor netral `0.5`. Untuk Seimbang: `max(0, 1 - (|p-.15| + |k-.55| + |l-.30|)/2)`. Rasio 15/55/30 adalah parameter awal prototipe, bukan saran medis individual.

Rumus Seimbang 15/55/30 di atas tetap berlaku pada endpoint content-based lama. Pada endpoint Hybrid, label survei Seimbang berarti tidak memprioritaskan makro tertentu; skor content-based hybrid menjadi `100 × skor_kalori` tanpa komponen rasio makro, kemudian digabung dengan skor ML sesuai alpha. Kategori input model dipetakan ke label training `Seimbang (tidak ada prioritas khusus)`.

Skor CB `= 100 × (0.5 × skor kalori + 0.5 × skor prioritas)` dalam rentang 0–100. Bobot 50:50 adalah parameter awal prototipe. Urutkan skor asli menurun lalu ID makanan menaik; pembulatan hanya untuk tampilan. Tampilkan hingga tiga kandidat tanpa ambang minimum. Skor bukan prediksi ML, probabilitas, atau jaminan keamanan alergi.

Rating survei lama tentang “Seimbang” merekam makna responden (tidak ada prioritas khusus), bukan kedekatan dengan rasio 15/55/30. Data dan rating historis tidak ditransformasikan agar cocok dengan definisi baru; label tersebut memiliki perbedaan semantik dan tidak boleh dipakai sebagai label langsung untuk melatih skor seimbang tanpa pelabelan ulang yang sah.

## 2. Prasyarat

- Python **3.10+** (disarankan 3.12)
- pip / virtual environment
- MySQL/MariaDB (untuk lingkungan utama) — atau SQLite untuk pengembangan/pengujian lokal

---

## 3. Instalasi

Buat virtual environment sebelum memasang dependensi. Salin `.env.example` ke `.env` hanya jika `.env` belum tersedia; isi `DATABASE_URL` dengan database pengembangan yang sudah disiapkan. Jangan menjalankan migrasi atau impor terhadap database yang belum diperiksa.

```bash
# 1. Clone / masuk ke folder proyek
cd nutrirec-ai-backend

# 2. Buat virtual environment
python -m venv .venv
source .venv/bin/activate

# 3. Install dependensi
pip install -r requirements.txt

# 4. Salin file environment contoh
cp .env.example .env

# 5. (Opsional) Generate aplikasi key tidak diperlukan untuk FastAPI,
#    namun pastikan variabel DATABASE_URL sudah diisi.
```

---

## 4. Konfigurasi

File `.env` diperlukan. Contoh konfigurasi (jangan di-commit; jangan tampilkan kredensial):

```env
DATABASE_URL=mysql+pymysql://nutrirec_user:<password>@<host>:3306/nutrirec_db
APP_ENV=development
DEBUG=true
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:5500,http://127.0.0.1:8001,http://localhost:8001
DATASET_VERSION=food-v2-demo-PD11-R2
```

Aturan pemetaan:

| Variabel        | Keterangan                                        |
|----------------|---------------------------------------------------|
| `DATABASE_URL` | SQLAlchemy URL (MySQL default; bisa SQLite)       |
| `APP_ENV`      | development / production                         |
| `DEBUG`        | mode debug                                       |
| `ALLOWED_ORIGINS` | CORS allowed origins (dipisah koma)         |
| `DATASET_VERSION` | versi dataset aktif                           |

---

## 5. Migrasi Database (Alembic)

```bash
alembic upgrade head
```

Migrasi yang tersedia:

1. `0001` — Migrasi awal: membuat tabel `target_kalori`, `prioritas_nutrisi`, `alergen`,
   `makanan`, `informasi_gizi`, `kandungan_alergen`.
2. `0002` — Migrasi data referensi target kalori, prioritas nutrisi, dan alergen.
3. `0003` — Menghapus ambang prioritas legacy yang tidak dipakai dan menyelaraskan
   keterangan dengan normalisasi min-max. Migrasi ini mengubah tabel referensi saja;
   tidak mengubah rating survei atau data makanan.

---

## 6. Impor Dataset

```bash
python scripts/import_dataset.py --file ../data/Dataset_makanan.xlsx
python scripts/import_dataset.py --file ../data/Dataset_makanan.xlsx --dry-run
```

Impor katalog tidak menggunakan kolom `STATUS ALERGEN` lama untuk menaikkan
status verifikasi. Relasi yang sudah ada tidak dihapus atau ditimpa; relasi baru
dimulai sebagai `Belum diverifikasi`. Untuk sinkronisasi bukti verifikasi,
gunakan perintah khusus berikut (dry-run adalah mode default dan tidak menulis
database):

```bash
python scripts/sync_allergen_verification.py --file ../data/Dataset_makanan.xlsx --dry-run
python scripts/sync_allergen_verification.py --file ../data/Dataset_makanan.xlsx --apply
```

Workbook mempertahankan sheet yang ada dan menggunakan sheet `Verifikasi
Alergen` dengan kolom `ID Makanan`, `Nama Makanan`, `ID Alergen`, `Nama
Alergen`, `Bahan Penyebab`, `Status Verifikasi`, `Sumber Referensi`, dan
`Catatan Verifikasi`. `WAKTU VERIFIKASI` dan `ID PENGELOLA` dapat ditambahkan
sebagai kolom audit opsional. Sinkronisasi memvalidasi pasangan ID dan nama
terhadap database serta pasangan di sheet `Dataset`. Hanya status
`Terverifikasi` dengan bahan, sumber referensi, dan catatan yang lengkap yang
dapat direncanakan untuk sinkronisasi; baris pending diabaikan. Kolom audit
database bersifat nullable dan harus tersedia sebelum perubahan diterapkan.
Pasangan tidak pernah dihapus. Tinjau dry-run dan dapatkan persetujuan sebelum
menjalankan `--apply`; perintah apply bukan bagian dari setup biasa.

Aturan impor:

- Membaca sheet `Dataset` dari file Excel (openpyxl, `data_only=True`).
- Mempertahankan ID makanan (kolom A) dan angka sumber dari dataset.
- Menggunakan transaksi; error pada salah satu baris menolak seluruh impor (rollback).
- Idempotent: aman dijalankan ulang tanpa duplikasi (update path).
- Menolak data tidak valid (kolom wajib kosong, nilai nutrisi tidak valid, token alergen tidak dikenal).
- Menyimpan status verifikasi alergen dari dataset (default `Belum diverifikasi`).

---

## 7. Menjalankan Aplikasi

```bash
uvicorn app.main:app --reload
```

Atau dengan `python -m uvicorn app.main:app --reload`.

---

## 8. Pengujian

Jalankan dari direktori backend dengan virtual environment aktif. Untuk worktree terpisah, arahkan `NUTRIREC_TEST_ARTIFACT_ROOT` ke root lokal tepercaya yang memuat katalog `data/DatasetMakanan.csv` dan `data/Dataset_makanan.xlsx`, model legacy dan Phase 5 run 002 di bawah `data/`, serta `nutrirec-ai-backend/docs/{NutriRec_Audit_52,ALLERGEN_REVIEW_SHEET}.csv`. Tanpa variabel ini, tes memakai root checkout saat ini. Jangan salin model atau data privat ke Git. Jangan gunakan model joblib dari sumber yang tidak dipercaya.

```bash
export NUTRIREC_TEST_ARTIFACT_ROOT=/path/to/trusted/project
DATABASE_URL='sqlite:///:memory:' APP_ENV=development python -m pytest -q \
  tests/test_hybrid_recommendations.py tests/test_allergen_catalog.py \
  tests/test_source_audit_import.py tests/test_import_dataset_relations.py \
  tests/test_allergen_owner_migration.py tests/test_process_survey_version.py
```

Variabel ini hanya mengatur fixture tes di atas, bukan lokasi data aplikasi. Tes riset lain dapat memerlukan snapshot survei dan hasil eksperimen privat di checkout masing-masing.

Tes backend mencakup health check, foods API, reference data, validasi personalisasi,
CBF, endpoint hybrid, pemuatan/inferensi model, skor, alergi, hasil kosong, dan artefak.
Mayoritas tes layanan memakai SQLite in-memory; jalankan juga request HTTP langsung pada
database pengembangan untuk memverifikasi integrasi runtime. Tes fungsional tidak
membuktikan kualitas rekomendasi Top 3 atau kesiapan model produksi.

---

## 9. Endpoint API Saat Ini

### `GET /health`

Status aplikasi.

### `GET /ready`

Kesiapan koneksi database.

### `GET /api/v1/foods`

Daftar seluruh makanan beserta informasi gizi dan alergen.

### `GET /api/v1/foods/{id_makanan}`

Detail satu makanan.

### `GET /api/v1/reference-data`

Data referensi kiosk: target kalori, prioritas nutrisi, dan alergen.

### `POST /api/v1/recommendations/content-based`

Rekomendasi konten (content-based) — **mode prototipe** pada tahap ini.

Request body (menggunakan schema `PermintaanPersonalisasi` yang sudah ada):

```json
{
  "target_kalori_id": 2,
  "prioritas_id": 1,
  "status_alergi": false,
  "alergen_ids": []
}
```

Response:

```json
{
  "mode": "prototipe",
  "versi_aturan": "PD11-R2",
  "jumlah_kandidat": 1,
  "kandidat": [
    {
      "id_makanan": 1,
      "nama_makanan": "Bihun Goreng Sayur",
      "deskripsi_porsi": "1 porsi (200 g)",
      "berat_porsi_gram": null,
      "kalori": "310.00",
      "protein": "8.00",
      "karbohidrat": "55.00",
      "lemak": "7.00",
      "skor_kalori": 1.0,
      "skor_prioritas": 0.0,
      "skor_content_based": 50.0
    }
  ],
  "pesan_kosong": null
}
```

Response contoh di atas adalah ilustrasi format endpoint CBF lama dan bukan hasil pengujian dataset terkini.

Aturan layanan pada mode prototipe:

- Alergi adalah **filter wajib**. Jika `status_alergi: true`, wajib memilih satu atau
  lebih alergen; makanan yang mengandung salah satu ID tersebut, memiliki relasi kosong,
  atau memiliki status verifikasi yang belum terverifikasi dikeluarkan. Jika false,
  `alergen_ids` harus kosong.
- Kalori dan prioritas nutrisi digunakan sebagai **skor**, bukan filter wajib.
- Rentang kalori: Rendah < 300; Sedang 300–500 (inklusif); Tinggi > 500 kkal per porsi.
- Prioritas nutrisi dipilih tepat satu dan hanya menjadi skor, bukan filter.
  Pada endpoint content-based lama, Protein/Karbohidrat/Lemak memakai normalisasi
  min-max proporsi energi seluruh katalog bergizi valid, sebelum filter alergi;
  rentang konstan memberi skor netral 0.5. Content-based lama tetap memakai acuan
  Seimbang 15/55/30 sebagai parameter prototipe, bukan saran medis individual.
- Energi makro = 4×protein + 4×karbohidrat + 9×lemak; nilai kalori sumber tetap utuh.
- **Skor CB** = 100 × (0.5 × skor_kalori + 0.5 × skor_prioritas), rentang 0–100;
  bobot 50:50 adalah parameter awal. Bukan prediksi ML, probabilitas, atau keamanan alergi.
- Maksimal 3 kandidat, diurutkan skor asli menurun, lalu `id_makanan` naik jika seri;
  pembulatan hanya untuk presentasi. Tidak ada ambang skor minimum.
- Data gizi kosong/non-numerik, non-finite, negatif, atau berenergi makro tidak positif
  tidak diberi skor; service mencatat alasan dan melewatinya. Angka kalori sumber tidak
  dipaksa sama dengan energi makro. Data tanpa alergi terverifikasi tidak diloloskan
  ketika filter alergi aktif.
- Jika tidak ada kandidat yang lolos, respons dikembalikan dengan
  `jumlah_kandidat: 0`, `kandidat: []`, dan `pesan_kosong` diisi. Kegagalan database
  menghasilkan HTTP 503, bukan disamakan dengan katalog kosong.
- Jika ID referensi tidak dikenal, endpoint mengembalikan **HTTP 400** dengan detail
  alasan.

### `POST /api/v1/recommendations/hybrid`

Endpoint hybrid yang dipakai frontend Laravel. Request memakai schema personalisasi yang
sama dengan endpoint CBF:

```json
{
  "target_kalori_id": 2,
  "prioritas_id": 1,
  "status_alergi": false,
  "alergen_ids": []
}
```

Respons sukses berisi `mode`, `versi_model`, `alpha`, `jumlah_kandidat`, `kandidat`,
`pesan_kosong`, dan `peringatan`. Setiap kandidat menyertakan `id_makanan`,
`nama_makanan`, `kalori`, `protein`, `karbohidrat`, `lemak`, `skor_content_based`,
`skor_ml`, dan `skor_hybrid` (serta deskripsi/berat porsi). Ketiga skor adalah angka
0–100; komponen skor tersedia agar nilai akhir dapat diaudit. Laravel menampilkan
`skor_hybrid` sebagai Skor Kesesuaian.

Alur hybrid:

1. Validasi request dan ID referensi; ID target/prioritas/alergen yang tidak dikenal
   ditolak dengan HTTP 400. Request yang gagal validasi schema/aturan alergi mendapat 422.
2. Menu dengan nutrisi kosong, non-numerik, non-finite, negatif, atau energi makro tidak
   positif dikeluarkan. Menu tanpa relasi alergen atau dengan relasi yang belum
   `Terverifikasi` juga tidak diloloskan; menu yang cocok dengan salah satu alergen pilihan
   pengguna dikeluarkan. Daftar alergi kosong pada katalog tidak dianggap bukti bebas alergen.
3. Target kalori dan prioritas mengarahkan skor CBF; keduanya **bukan ambang filter**.
   Kalori memakai `calorie_score`. Protein/Karbohidrat/Lemak memakai min-max proporsi
   energi makro pada katalog bergizi valid. Untuk prioritas hybrid Seimbang, komponen CBF
   memakai skor kalori saja karena label survei berarti tidak ada prioritas makro khusus.
   Endpoint CBF lama tetap memakai acuan komposisi prototipe 15/55/30.
4. Random Forest tersimpan menerima fitur dengan urutan dan schema yang diverifikasi
   terhadap manifest training: target, prioritas, status/alergen, serta kalori dan makro
   menu. Dari probabilitas rating `p(1)…p(4)`, rating harapan adalah
   `E[r] = Σ(r × p(r))`; skor ML adalah `100 × (E[r] − 1) / 3`.
5. Penggabungan menggunakan `alpha = 0.5`:
   `skor_hybrid = alpha × skor_content_based + (1 − alpha) × skor_ml`.
   Kandidat diurutkan dengan skor hybrid menurun; jika seri, `id_makanan` menaik.
   Hanya tiga teratas yang dikirim, tanpa ambang minimum skor. Pengulangan request yang
   sama mempertahankan urutan untuk data/model yang sama; perbandingan numerik memakai
   toleransi floating-point, bukan kesamaan digit biner.

Jika tidak ada kandidat, endpoint tetap mengembalikan HTTP 200 dengan
`jumlah_kandidat: 0`, `kandidat: []`, dan `pesan_kosong` yang menjelaskan bahwa tidak ada
kandidat lolos filter alergi/validasi gizi. Kegagalan database atau artefak/model
menghasilkan HTTP 503; skor internal yang melanggar kontrak menghasilkan HTTP 500.
Error internal model tidak dikirimkan kepada pemanggil.

Contoh respons struktural (angka skor hanya ilustrasi):

```json
{
  "mode": "hybrid_eksploratif",
  "versi_model": "Random Forest:pd11-r2-cleanup-003",
  "alpha": 0.5,
  "jumlah_kandidat": 1,
  "kandidat": [{
    "id_makanan": 10,
    "nama_makanan": "Contoh Menu",
    "deskripsi_porsi": "1 porsi",
    "berat_porsi_gram": null,
    "kalori": "342.00",
    "protein": "27.00",
    "karbohidrat": "4.00",
    "lemak": "22.00",
    "skor_content_based": 90.0,
    "skor_ml": 70.0,
    "skor_hybrid": 80.0
  }],
  "pesan_kosong": null,
  "peringatan": "Hybrid memakai artefak ML eksploratif, bukan model produksi; skor bukan probabilitas, saran medis, atau jaminan keamanan alergi."
}
```

Respons kosong tetap mencantumkan `alpha`, `peringatan`, versi eksperimen, daftar kandidat
kosong, dan pesan kosong. Tidak ada kandidat yang diberi skor ML jika seluruhnya tersaring.
Nilai `skor_hybrid` adalah skor pengurutan, bukan probabilitas kesukaan, rekomendasi medis,
atau jaminan bebas alergen.

### Status penyelarasan kebutuhan

Aturan API di atas mendukung usulan teknis FR-05 (filter alergi dan validasi katalog,
kemudian hitung kecocokan kalori/prioritas) serta FR-07 (peringkat gabungan CBF–ML).
Bagian ini adalah dokumentasi perilaku implementasi, bukan perubahan dokumen kebutuhan
resmi. Ambang nutrisi baru dan perubahan bobot tidak dibuat.

---

## 10. Contoh Request dan Response

### `GET /api/v1/foods`

Request:

```http
GET /api/v1/foods
```

Response:

```json
{
  "total": 0,
  "items": []
}
```

### `GET /api/v1/reference-data`

Request:

```http
GET /api/v1/reference-data
```

Response (struktural):

```json
{
  "target_kalori": [...],
  "prioritas_nutrisi": [...],
  "alergen": [...]
}
```

---

## 11. Catatan Penting

- Daftar alergen kosong **tidak** berarti makanan bebas alergen.
- Alergi adalah filter wajib pada proses rekomendasi.
- Makanan dengan informasi alergen belum terverifikasi wajib dikeluarkan apabila pengguna
  memiliki alergi.

---

## 12. Persiapan Data Survei (Sebelum Pelatihan ML)

Skrip persiapan data survei berada di `scripts/prepare_survey.py`.

Header makanan boleh memakai nomor pertanyaan atau hanya nama; kapitalisasi
dan spasi dinormalisasi, sedangkan header asli dipertahankan untuk audit.
Nama harus ada dalam pemetaan eksplisit dan tidak boleh berulang. Nomor
pertanyaan bukan ID makanan. Rating kosong tetap dicatat.

`siap_ml` selalu `false` pada tahap persiapan: tidak adanya kesalahan bukan
persetujuan pelatihan. `alasan_belum_siap_ml` mencantumkan tahap persiapan dan
ID database yang belum diverifikasi, serta masalah kualitas yang ditemukan.

Jalankan dari direktori backend. Jika sumber berada di direktori induk seperti
pada proyek ini, gunakan `../data/` sebagai awalan seluruh path data. Contoh:

```bash
.venv/bin/python scripts/prepare_survey.py --file "$NUTRIREC_SURVEY_SOURCE" --foods "$HOME/NutriRec-AI-Private-Archive/Datasets/catalog-snapshots/2026-12-15/Dataset_makanan_fix.xlsx" --output-dir ../data/processed --dry-run
```

Hilangkan `--dry-run` untuk ekspor. `lolos_pemeriksaan_dasar` hanya menyatakan
pemeriksaan jawaban dasar, bukan kesiapan ML. `penanda_kiriman` dan
`penanda_penilaian` memisahkan informasi kualitas dari `alasan_tahan`.
Kolom `pemetaan_makanan_terkonfirmasi` menyatakan keputusan pemetaan nama,
bukan bukti kecocokan ID dengan database terpasang. NO Excel digunakan oleh
skrip impor sebagai ID makanan, tetapi isi database belum diverifikasi secara
offline. ID referensi migrasi memakai auto-increment dan juga perlu diperiksa.

### 12.1. File

- Sumber survei: `data/NutriRec-AI (Jawaban).xlsx`
- Katalog runtime/demo aktif: `data/Dataset_makanan.xlsx` (food-v2-demo-PD11-R2).
- Snapshot Fix yang dipatok untuk reproduksi survey-v001 disimpan di arsip privat `Datasets/catalog-snapshots/2026-12-15/`; jangan menggantinya dengan katalog aktif.
- Hasil pemeriksaan awal: `data/survey_review/`
- Output persiapan: `data/processed/`

### 12.2. Perintah

Untuk memproses snapshot historis, set `NUTRIREC_SURVEY_SOURCE` ke lokasi privat file survei sumber sebelum menjalankan contoh berikut. Jangan salin file survei ke deployment bundle.

```bash
# Dry-run: baca, validasi, tampilkan ringkasan; tidak menulis file
python scripts/prepare_survey.py \
  --file "../data/NutriRec-AI (Jawaban).xlsx" \
  --foods "$HOME/NutriRec-AI-Private-Archive/Datasets/catalog-snapshots/2026-12-15/Dataset_makanan_fix.xlsx" \
  --output-dir ../data/processed \
  --dry-run

# Export: menulis survey_responses.csv, survey_ratings_long.csv, survey_validation_report.json
python scripts/prepare_survey.py \
  --file "../data/NutriRec-AI (Jawaban).xlsx" \
  --foods "$HOME/NutriRec-AI-Private-Archive/Datasets/catalog-snapshots/2026-12-15/Dataset_makanan_fix.xlsx" \
  --output-dir ../data/processed
```

### 12.3. Arti Setiap Output

- `survey_responses.csv`: satu baris per kiriman (profil asli + hasil pemetaan + source_row + penanda).
- `survey_ratings_long.csv`: satu baris per penilaian makanan (response_id, target/prioritas/alergen ter-mapping, nama_makanan_survei, id_makanan, rating_asli, rating, status, alasan_tahan/penanda).
- `survey_validation_report.json`: jumlah kiriman/penilaian, status penilaian, distribusi rating, penanda kualitas, grup duplikat, pemetaan belum konfirmasi.

### 12.4. Penanda Kualitas & Keputusan yang Perlu Ditinjau

- `konflik_tanpa_alergi_dengan_pilihan`: tanpa alergi namun mengisi pilihan alergen.
- `konflik_alergi_tanpa_pilihan`: alergi namun tidak ada pilihan alergen. Ini menggantikan nama lama `konflik_alergi_dengan_pilihan`.
- `rating_1_tanpa_alergi`: rating 1 diberikan pada responden tanpa alergi.
- `kemungkinan_duplikat`: jawaban identik selain timestamp.
- `rating_seragam`: seluruh rating seragam.
- `pemetaan_makanan_belum_dikonfirmasi`: pemetaan makanan survei -> dataset belum konfirmasi (saat ini: Capcay).

### 12.5. Perbedaan Makna "Seimbang"

- Pada survei dan model eksploratif: "Seimbang (tidak ada prioritas khusus)" berarti pengguna tidak memilih prioritas makro tertentu.
- Pada hybrid, arti tersebut dipertahankan: skor CB hanya kecocokan kalori, kategori model dikirim dengan label training legacy, lalu keduanya digabung dengan alpha.
- Hanya endpoint content-based lama yang tetap memakai acuan komposisi 15% protein / 55% karbohidrat / 30% lemak. Perilaku endpoint tersebut tidak diubah.

### 12.6. Pembagian Data ML

- Pembagian train/validation/test kelak harus memakai `response_id` (bukan timestamp/source_row) untuk mencegah satu kiriman muncul di beberapa kelompok.

## 13. Kandidat eksperimen survei

Jalankan dari direktori backend:

```bash
.venv/bin/python scripts/build_survey_candidate.py \
  --responses ../data/processed/survey_responses.csv \
  --ratings ../data/processed/survey_ratings_long.csv \
  --validation-report ../data/processed/survey_validation_report.json \
  --output-dir ../data/candidate --dry-run
```

Hilangkan `--dry-run` untuk ekspor. `survey_candidate.csv` berisi penilaian
terpilih; `survey_excluded.csv` menyimpan seluruh pengecualian beserta semua
alasan; `survey_candidate_report.json` berisi rekonsiliasi, distribusi, dan hash
ketiga masukan. Kiriman tertahan, penilaian tidak lolos dasar, atau pemetaan
makanan tanpa ID/belum terkonfirmasi dikecualikan. Duplikasi dan rating seragam
tetap dipertahankan sebagai penanda. Hasil adalah **kandidat eksperimen**, bukan
data siap training; ID backend dan makna Seimbang masih harus ditinjau.
Timestamp bukan fitur; `response_id` dan `source_row` hanya metadata audit.
Pembagian kelak harus berdasarkan `response_id`, dan kelompok jawaban identik
perlu dipertimbangkan bersama agar tidak bocor antarkelompok evaluasi.

## 14. Versi survei dan identitas kiriman

Letakkan ekspor baru di `../data/` tanpa menimpa sumber lama. Dari backend,
contoh pemeriksaan snapshot penuh (selalu pilih dataset version baru):

```bash
.venv/bin/python scripts/version_survey.py \
  --file '../data/NutriRec-AI (Jawaban).xlsx' \
  --dataset-version survey-v002 --form-version legacy-v1 \
  --source-namespace nutrirec-survey --mode snapshot \
  --versions-root ../data/survey_versions --registry ../data/survey_registry.json \
  --previous-version survey-v001 --dry-run
```

Hapus `--dry-run` untuk menerbitkan. `snapshot` adalah isi lengkap ekspor,
bukan tambahan ke versi sebelumnya; kiriman yang tidak muncul dilaporkan,
bukan dihapus. `incremental` hanya berisi tambahan dan membutuhkan versi
sebelumnya; registry versi mencatat gabungan UID dan sumber sebelumnya, sedangkan
`source.xlsx` dan sidecar menyimpan kiriman dari ekspor incremental saja.
Gunakan arsip versi sebelumnya untuk merekonstruksi data gabungan.

Sumber saat ini tidak mempunyai ID kiriman asli. Timestamp dan fingerprint
jawaban kanonis hanya bukti pencocokan satu-ke-satu, bukan identitas orang.
UID, response_id, source_row, dan timestamp bukan fitur ML. Timestamp sama
dengan jawaban berubah atau kecocokan jamak ditahan dan dicetak untuk review.
Keputusan JSON lewat `--decisions` berbentuk
`{"2": {"submission_uid": "UID-atau-baru", "alasan": "hasil review"}}`;
gunakan `baru` untuk kiriman baru. Keputusan dan hash-nya dicatat pada versi.
Perubahan form_version tidak digabung dengan versi sebelumnya secara otomatis.

Setiap versi disimpan di `../data/survey_versions/<dataset_version>/`; registry
lokal di `../data/survey_registry.json`. Ekspor processed/candidate lama tidak
diubah. Penerbitan membuat direktori lengkap dahulu, kemudian mengganti registry
secara atomik. Jika proses terputus di antaranya, direktori versi dapat tertinggal
tanpa entri registry; hentikan impor dan tinjau/rekonsiliasi secara manual,
jangan menghapus atau menimpa arsip secara otomatis.

## 15. Memproses snapshot yang sudah diterbitkan

Dari backend, periksa terlebih dahulu tanpa menulis berkas:

```bash
.venv/bin/python scripts/process_survey_version.py \
  --version-dir ../data/survey_versions/survey-v001 \
  --foods "$HOME/NutriRec-AI-Private-Archive/Datasets/catalog-snapshots/2026-12-15/Dataset_makanan_fix.xlsx" --dry-run
```

Untuk ekspor, hilangkan `--dry-run` dan tambahkan `--run-id run-001`
(pilih ID baru untuk setiap run). Hasil tersimpan di
`survey-v001/processing/<run-id>/`, terpisah dari arsip dan hasil lama.
Hanya snapshot didukung; incremental ditolak sampai rekonstruksi lengkap
tersedia. Hasil tetap kandidat eksperimen, bukan data siap training.

`submission_uid` mengidentifikasi kiriman lintas versi, bukan orang. UID,
`dataset_version`, `form_version`, `source_namespace`, `response_id`,
`source_row`, dan timestamp adalah metadata audit, bukan fitur ML. Manifest
pemrosesan mencatat hash masukan, aturan dan keluaran agar hasil dapat diaudit.

### Pemeriksaan fungsional hybrid eksploratif

Catatan historis: matriks 36 input pada `data/experiments/survey-v001/hybrid-scenario-matrix-005/` dibuat dengan katalog Revisi dan tidak mewakili katalog aktif. Snapshot historis berada di arsip privat; untuk reproduksi, gunakan sumber yang dicatat pada manifest, bukan katalog aktif. Hasil uji fungsional bukan bukti peningkatan kualitas atau model produksi.

## 16. Eksperimen ML awal offline

Instal dependensi `requirements.txt`, termasuk scikit-learn 1.5.2. Dari backend:

```bash
.venv/bin/python scripts/run_ml_experiment.py \
  --features-dir ../data/experiments/survey-v001/features-v001 \
  --output-dir ../data/experiments/survey-v001/experiment-001 \
  --seed 42 --dry-run
```

Hilangkan `--dry-run` untuk mengevaluasi; keluaran yang sudah ada tidak ditimpa.
Protokolnya GroupKFold lima fold tanpa tuning atau holdout final. Dummy, Decision
Tree, Random Forest, dan KNN menggunakan fold sama serta preprocessing yang
di-fit hanya pada train tiap fold. Metrik mencakup accuracy, macro-F1 empat kelas,
MAE, per kelas dan confusion matrix. Rata-rata/std fold bersifat deskriptif.
Kelas langka mungkin tidak tersedia di beberapa fold. Probabilitas belum
terkalibrasi; eksperimen ini bukan validasi produksi atau jaminan keamanan alergi.

### Analisis kesalahan OOF

```bash
.venv/bin/python scripts/analyze_ml_errors.py \
  --experiment-dir ../data/experiments/survey-v001/experiment-001 \
  --features-dir ../data/experiments/survey-v001/features-v001 \
  --output-dir ../data/experiments/survey-v001/error-analysis-002 --dry-run
```

Hilangkan `--dry-run` untuk menulis analisis ke direktori baru. Analisis tidak
melatih ulang model; kesalahan per kelas, profil, makanan, dan fold bersifat
deskriptif, khususnya untuk subkelompok kecil dan kelas langka.

## Rekomendasi stateless

Versi terbaru memproses input dan mengembalikan rekomendasi tanpa menyimpan request/response rekomendasi ke database. Header legacy `X-Session-ID` diabaikan. `sessionStorage` frontend tetap menyimpan state wizard saja, bukan riwayat rekomendasi.

Migration Alembic `0006` menghapus tabel riwayat rekomendasi saat deployment. `downgrade` membuat ulang struktur tabel, tetapi tidak dapat memulihkan data yang telah dihapus.
