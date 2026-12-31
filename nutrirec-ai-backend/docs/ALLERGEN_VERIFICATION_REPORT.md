# NutriRec AI — Revisi 1: verifikasi alergen

Audit lokal 28 Desember 2026 (WIB), basis Git `e5f4aa5` dengan perubahan lokal sebelumnya. Tujuan: lacak setiap risiko dan cegah rekomendasi tanpa dasar. Demo akademik, bukan penilaian klinis.

## Sumber dan kondisi awal

- `data/DatasetMakanan.csv` (lokal), katalog operasional proyek NutriRec AI, tahun publikasi tidak dicantumkan, diakses 2026-12-28. SHA-256 awal `b1bb66808c85032187432cf02a4155258813a7a3ee8c9c35614bba5ce35345e5` cocok dengan Metadata Excel. Kini `1b4b2c630594d68f9ef6a66137bb8f595190da3fee57b7d16d8b9ff6439c21af`. Hanya 20 status tingkat makanan dikoreksi dari Terverifikasi menjadi Belum diverifikasi; pengembalian substitusi di memori mereproduksi hash awal. Tidak ada perubahan gizi, porsi atau pasangan.
- `data/Dataset_makanan.xlsx` (lokal), snapshot model proyek, publikasi tidak dicantumkan, diakses 2026-12-28. SHA-256 `6269615f44db0b819fa9e85e47a75c1d2ae32436a2a84ff858887dd5939cb02c` cocok dengan checksum lokal. Versi `food-v2-demo-PD11-R2` sesuai DB. Sheet Dataset kolom M/P dan Review Alergen mendokumentasikan risiko, bukan persetujuan. Tidak ada sheet Verifikasi Alergen. Metadata historis tidak diubah. [Konfigurasi](../scripts/catalog_paths.py) membedakan CSV operasional dan Excel penelitian. Importer membutuhkan `--file`; API membaca DB, bukan CSV langsung.
- SQLite backend `nutrirec-dev.db` lokal dibuka `mode=ro`, revisi 0006. File senama di root kosong (0 byte), tidak digunakan. 20 ID dan nama cocok. Sebelum/sesudah: Excel 52, DB 52 (pasangan identik), CSV 42. Irisan 42, Excel saja 10, CSV saja 0, gabungan 52. Tidak ada pasangan duplikat, FK rusak atau nama tidak terpetakan. FK diperiksa dengan `PRAGMA foreign_key_check` dan perbandingan ID. DB: 52 belum diverifikasi; 52 masing-masing tanpa sumber bukti, identitas pemeriksa dan waktu; 0 disetujui. Kolom bahan bukan bukti. Tidak ada penulisan DB lokal.
- [Sumber resmi dan kategori](ALLERGEN_SOURCES.md) menjelaskan bahaya umum, bukan pemakaian bahan. Lembar lokal 52 relasi `ALLERGEN_REVIEW_SHEET.csv` merujuk sel, catatan, URL dan pertanyaan per pasangan. Seluruhnya diperiksa teknis, menunggu ahli; 10 konflik merupakan bagian dari 52, bukan tambahan. Tidak ada persetujuan terdokumentasi.

## Pemeriksaan 20 menu

Tautan per baris: judul halaman NutriNusa, diakses langsung 2026-12-28. Tahun dalam kurung adalah tahun tinjauan yang ditampilkan, bukan tahun publikasi (tidak diketahui). Tag yang terbaca hanya petunjuk variasi umum; tidak membuktikan bahan penjual, ketiadaan bahan, maupun keamanan. Catatan bahan berasal dari Excel dan bukan resep terkonfirmasi. Untuk **setiap baris**, bahan utama/tambahan, bumbu, saus, pelengkap, pelapis, pengikat, minyak, produk olahan, substitusi resep dan kontak silang (alat, penyimpanan, penggorengan, penyajian) belum dapat dipastikan. Minta resep per varian, label/merek dan prosedur dapur, termasuk untuk komponen yang tidak disebut.

|ID|Sumber umum|CSV|Excel saja|Tag/keterangan publik relevan|Bahan indikatif dan tindak lanjut|
|---|---|---|---|---|---|
|1|[Bihun Goreng Sayur](https://nutrinusa.id/kalori/bihun-goreng-sayur) (2025)|Telur, Kedelai, Jagung|—|telur, kedelai; tag gluten dan bebas gluten bertentangan|Bihun jagung, telur, kecap; periksa gandum pada saus dan jenis bihun.|
|2|[Nasi Uduk (Porsi Standar)](https://nutrinusa.id/kalori/nasi-uduk) (2026)|Telur, Kedelai, Kelapa, Beras|—|kelapa|Beras, santan, telur, tempe; cek bihun, orek, sambal dan variasi topping.|
|3|[Sup Tahu Telur (Egg Drop Soup)](https://nutrinusa.id/kalori/sup-tahu-telur) (2026)|Kedelai, Telur, Jagung|—|telur, kedelai|Tahu, telur, maizena; cek bahan kaldu, penyedap dan saus.|
|4|[Lemper Ayam](https://nutrinusa.id/kalori/lemper-ayam) (2026)|Ayam, Kelapa, Beras|—|ayam|Ketan, santan, ayam; bedakan pembungkus telur Semar Mendem, cek isian.|
|5|[Soto Ayam Bening](https://nutrinusa.id/kalori/soto-ayam-bening) (2026)|Ayam, Beras|Kacang-kacangan|ayam, telur|Ayam, bihun beras; konfirmasi telur pendamping, taburan dan kaldu.|
|6|[Bakso Sapi Kuah (Tanpa Mie)](https://nutrinusa.id/kalori/bakso-sapi) (2026)|Daging sapi|—|gluten|Sapi, tapioka; periksa pengikat telur, kedelai, serealia dan kaldu olahan.|
|7|[Rawon Daging Sapi](https://nutrinusa.id/kalori/rawon-daging) (2026)|Daging sapi, Telur|Kacang-kacangan, Kedelai, Kelapa|alergen tidak tercatat|Sapi, telur bebek; periksa bumbu, kaldu dan pelengkap tiap varian.|
|8|[Nasi Goreng](https://nutrinusa.id/kalori/nasi-goreng) (2026)|Telur, Beras|Kedelai|telur, kedelai|Nasi, telur; cek merek kecap, gandum dan saus campuran.|
|9|[Ayam Geprek](https://nutrinusa.id/kalori/ayam-geprek) (2026)|Ayam, Gandum|Telur|gluten, ayam|Ayam, terigu; cek perekat telur, premiks dan sambal.|
|10|[Ayam Bakar Taliwang](https://nutrinusa.id/kalori/ayam-bakar-taliwang) (2026)|Ayam, Udang/seafood|Kedelai|udang, ayam|Ayam, terasi udang; cek kecap dan olesan panggang.|
|11|[Ayam Goreng](https://nutrinusa.id/kalori/ayam-goreng) (2026)|Ayam|—|ayam|Ayam; cek marinasi, tepung, telur dan minyak penggorengan.|
|12|[Bubur Ayam](https://nutrinusa.id/kalori/bubur-ayam) (2026)|Ayam, Beras, Kacang-kacangan|Kedelai|kacang tanah, gluten, ayam|Beras, ayam, kacang tanah; cek cakwe, kerupuk, kaldu dan kecap.|
|13|[Dendeng Balado Basah](https://nutrinusa.id/kalori/dendeng-balado) (2026)|Daging sapi|—|alergen tidak tercatat|Sapi, cabai, bawang; cek marinasi, saus kemasan dan jenis minyak.|
|14|[Nasi Putih](https://nutrinusa.id/kalori/nasi-putih) (2026)|Beras|—|porsi berbeda; bukan resep penjual|Beras; cek penanak bersama, tambahan kaldu dan minyak. ID 14 tetap dikecualikan.|
|15|[Pecel Lele](https://nutrinusa.id/kalori/pecel-lele) (2026)|Ikan|—|ikan|Lele; cek terasi, sambal, pelapis dan penggorengan bersama.|
|16|[Sayur Sop](https://nutrinusa.id/kalori/sayur-sop) (2026)|Tidak teridentifikasi|Kacang-kacangan|alergen tidak tercatat|Sayuran dan buncis; jangan samakan buncis dengan kacang tanah. Cek kaldu.|
|17|[Lontong Sayur](https://nutrinusa.id/kalori/lontong-sayur) (2026)|Beras, Kelapa, Telur|—|telur, udang, gluten|Lontong, santan, telur; cek terasi/udang, kerupuk, serealia dan kuah.|
|18|[Mie Ayam](https://nutrinusa.id/kalori/mie-ayam) (2026)|Ayam, Kedelai, Gandum|—|ayam, gluten|Mi, ayam, kecap; cek telur dan terigu pada mi, label minyak dan kaldu.|
|19|[Nasi Padang Ayam Pop](https://nutrinusa.id/kalori/nasi-padang-ayam-pop) (2025)|Ayam, Kelapa, Beras|—|ayam|Nasi, ayam, kelapa; cek kuah gulai, lauk, sayur dan sambal per paket.|
|20|[Capcay Goreng / Kuah (Ayam)](https://nutrinusa.id/kalori/capcay) (2026)|Ayam, Jagung|Kedelai|ayam|Ayam, jagung muda; bedakan goreng/kuah, cek kecap, saus tiram (moluska), pengental.|

**Kasus tanpa relasi CSV:** ID 16 Sayur Sop. “Tidak teridentifikasi” berarti tidak diketahui. Excel/DB masih mencatat ID 8. Periksa jenis kacang dan komposisi kaldu, meski situs kini dapat dibuka. Tidak ada makanan tanpa relasi di Excel/DB.

**Indikasi baru terpisah dari relasi katalog:** telur pada 5, udang pada 17, asal serealia dari tag gluten pada 1, 6, 12, 17. Tag nomor 1 bertentangan. Jangan menyamakan gluten dengan gandum. Enam sinyal ditahan terhadap deklarasi negatif kategori terkait sampai klarifikasi; tidak dijadikan enam fakta komposisi. Cek juga susu, wijen, jenis kacang, moluska dan bahan tersembunyi lain. Tidak menambah ID atau fitur RF.

## Sepuluh usulan penghapusan historis

Sumber sel pada sheet Dataset. Ketiadaan di CSV tidak membuktikan ketiadaan pada menu. Tidak ada penghapusan atau persetujuan. Setiap pasangan tetap dalam daftar risiko dan DB lokal; impor CSV baru hanya membuat 42 pasangan, bukan menghapus riwayat risiko.

|ID dan makanan|ID dan alergen|Sebelumnya|Usulan sekarang|Dasar dan kekurangan bukti|Risiko penghapusan|Persetujuan|
|---|---|---|---|---|---|---|
|5 Soto Ayam Bening|8 Kacang-kacangan|Ada di Excel/DB; absen CSV|Pertahankan risiko|M6/P6; Ayam, bihun beras; konfirmasi telur pendamping, taburan dan kaldu. Tag: ayam, telur. Resep aktual tidak tersedia.|Paparan kacang-kacangan bisa luput dari filter|Menunggu|
|7 Rawon Daging Sapi|2 Kedelai|Ada di Excel/DB; absen CSV|Pertahankan risiko|M8/P8; Sapi, telur bebek; periksa bumbu, kaldu dan pelengkap tiap varian. Tag: alergen tidak tercatat. Resep aktual tidak tersedia.|Paparan kedelai bisa luput dari filter|Menunggu|
|7 Rawon Daging Sapi|4 Kelapa|Ada di Excel/DB; absen CSV|Pertahankan risiko|M8/P8; Sapi, telur bebek; periksa bumbu, kaldu dan pelengkap tiap varian. Tag: alergen tidak tercatat. Resep aktual tidak tersedia.|Paparan kelapa bisa luput dari filter|Menunggu|
|7 Rawon Daging Sapi|8 Kacang-kacangan|Ada di Excel/DB; absen CSV|Pertahankan risiko|M8/P8; Sapi, telur bebek; periksa bumbu, kaldu dan pelengkap tiap varian. Tag: alergen tidak tercatat. Resep aktual tidak tersedia.|Paparan kacang-kacangan bisa luput dari filter|Menunggu|
|8 Nasi Goreng|2 Kedelai|Ada di Excel/DB; absen CSV|Pertahankan risiko|M9/P9; Nasi, telur; cek merek kecap, gandum dan saus campuran. Tag: telur, kedelai. Resep aktual tidak tersedia.|Paparan kedelai bisa luput dari filter|Menunggu|
|9 Ayam Geprek|1 Telur|Ada di Excel/DB; absen CSV|Pertahankan risiko|M10/P10; Ayam, terigu; cek perekat telur, premiks dan sambal. Tag: gluten, ayam. Resep aktual tidak tersedia.|Paparan telur bisa luput dari filter|Menunggu|
|10 Ayam Bakar Taliwang|2 Kedelai|Ada di Excel/DB; absen CSV|Pertahankan risiko|M11/P11; Ayam, terasi udang; cek kecap dan olesan panggang. Tag: udang, ayam. Resep aktual tidak tersedia.|Paparan kedelai bisa luput dari filter|Menunggu|
|12 Bubur Ayam|2 Kedelai|Ada di Excel/DB; absen CSV|Pertahankan risiko|M13/P13; Beras, ayam, kacang tanah; cek cakwe, kerupuk, kaldu dan kecap. Tag: kacang tanah, gluten, ayam. Resep aktual tidak tersedia.|Paparan kedelai bisa luput dari filter|Menunggu|
|16 Sayur Sop|8 Kacang-kacangan|Ada di Excel/DB; absen CSV|Pertahankan risiko|M17/P17; Sayuran dan buncis; jangan samakan buncis dengan kacang tanah. Cek kaldu. Tag: alergen tidak tercatat. Resep aktual tidak tersedia.|Paparan kacang-kacangan bisa luput dari filter|Menunggu|
|20 Capcay Goreng / Kuah (Ayam)|2 Kedelai|Ada di Excel/DB; absen CSV|Pertahankan risiko|M21/P21; Ayam, jagung muda; bedakan goreng/kuah, cek kecap, saus tiram (moluska), pengental. Tag: ayam. Resep aktual tidak tersedia.|Paparan kedelai bisa luput dari filter|Menunggu|

## Implementasi dan keputusan teknis — 29 Desember 2026

- `app/core/allergen_review.py`: 10 pasangan Excel dan enam sinyal tambahan ditahan secara eksplisit. Periksa dan perbarui daftar ini hanya bersama keputusan ahli dan tes rekonsiliasi. ID stabil 1–11 sesuai seed 0002; jangan mengubah urutannya. Normalisasi kapital, spasi dan pemisah; nama ambigu atau tidak dikenal ditolak, token berulang disatukan. Impor utama dan cadangan menambah pasangan baru sebagai Belum diverifikasi, tidak mengganti bukti atau menghapus pasangan lama. Status asal CSV menjadi catatan, bukan persetujuan. Jangan gunakan importer cadangan sebagai sumber katalog operasional.
- `app/services/makanan_service.py`: validasi ID, kecocokan keberadaan, duplikat, status, versi dan cakupan setiap relasi sebelum pengurutan. Tanpa relasi atau status tidak dikenal selalu ditolak. Hanya demo tanpa pilihan alergi mengizinkan relasi belum diverifikasi. Jika memilih alergi, **setiap** relasi harus punya bukti valid dan cakupan negatif eksplisit untuk **semua** pilihan, tanpa kontradiksi. Karena belum ada bukti, seluruh pilihan alergi pada katalog kini menghasilkan daftar kosong. Mode ketat tanpa pilihan juga tetap menolak relasi belum diverifikasi. Jangan menghapus pilihan alergi untuk mendapatkan hasil.
- Acuan min-max tetap seluruh katalog valid sesuai PD11-R2; hanya kandidat lolos masuk ranking dan inferensi. Bila kosong, lewati penilaian dan fallback. `app/services/hybrid_service.py` memakai kandidat CBF yang sama, termasuk fallback. Tidak mengubah alpha 0.5, profil, rumus, 18 fitur, RF maupun hash Excel. Perubahan hash CSV perlu dicatat bila digunakan dalam manifest baru; evaluasi lama bukan bukti kelayakan saat ini. Tidak ada training atau aktivasi riwayat 0006.
- Endpoint makanan dan statistik menyamarkan klaim tanpa bukti sebagai Belum diverifikasi. CBF/Hybrid mengirim `peringatan` dan `pesan_kosong` yang sudah ada. Laravel menampilkan peringatan melalui `textContent` pada hasil maupun hasil kosong dan menyebut keterbatasan daftar pilihan. CLI menggunakan kebijakan yang sama; tidak ada jaminan klinis. Tidak ada perubahan skema DB atau kontrak API.

## Prosedur ahli dan batas validasi

1. Lengkapi salinan lembar dengan resep per penyedia, rancangan porsi/varian aktual, label produk, sumber dan tanggal akses asli, serta bukti kontrol kontak silang. Putuskan 10 konflik dan enam indikasi; jangan menyimpulkan ketiadaan dari daftar positif. Bila bukti bertentangan, tetap Belum diverifikasi dan minta koreksi. Keputusan penghapusan atau perluasan kategori memerlukan persetujuan terpisah.
2. Pihak kompeten mengisi nama, kualifikasi, keputusan, tanggal dan rujukan dokumen persetujuan. Kolom tersebut kosong pada penyerahan. Tinjauan teknis dan menunggu ahli dipetakan ke Belum diverifikasi. Hanya setelah persetujuan terdokumentasi boleh menyiapkan sheet terpisah `Verifikasi Alergen` pada salinan workbook, bukan mengedit snapshot model. CSV review bukan input otomatis sinkronisasi.
3. Gunakan identitas pasangan dan nama yang cocok, `BAHAN PENYEBAB`, `SUMBER REFERENSI`, `ID PENGELOLA` (identitas reviewer yang dapat ditelusuri) serta `WAKTU VERIFIKASI` aktual tanpa zona waktu sesuai DATETIME 0005. `CATATAN VERIFIKASI` berupa objek JSON dengan `versi_dataset` sesuai makanan, `sumber_id`, `akses_tanggal` ISO tidak setelah waktu verifikasi, `kualifikasi`, `bukti_komposisi`, `catatan`, `bukti_persetujuan`, `keputusan` Disetujui, `konflik_selesai` true, dan `bahan_ditinjau` berupa daftar ID unik yang mencakup relasi. `id_dinyatakan_tidak_ada` hanya ID yang secara eksplisit dinilai tidak ada dalam cakupan. Untuk daftar negatif tidak kosong wajib `kontaminasi_silang_ditinjau` true dan `status_kontaminasi` Risiko terkendali. Jangan mengisi nilai tersebut tanpa bukti. Validasi struktur bukan autentikasi kewenangan atau keaslian dokumen. Audit manusia dan pemeriksaan dry-run tetap wajib sebelum perubahan DB yang diotorisasi.

## Pengujian dan kesimpulan

Baseline terisolasi: 104 tes inti + 7 statistik/offline, 9 JS dan 9 PHP. Percobaan pertama dengan profil lokal menghasilkan 72 gagal termasuk HTTP 401; baseline development terisolasi lulus tanpa perubahan token. Kegagalan selama implementasi diperbaiki dan diuji ulang. Hasil final 29 Desember 2026, hitung sekali per tes:

|Runner|PASS|FAIL|SKIPPED|
|---|---:|---:|---:|
|pytest, 17 modul terkait|147|0|0|
|Node, kontrak dan DOM simulasi|10|0|0|
|PHPUnit, proxy HTTP palsu|9|0|0|
|Total|166|0|0|

Perintah dari direktori backend (dua perintah terakhir dari Laravel):

```bash
APP_ENV=development DATABASE_URL=sqlite:///:memory: DEMO_MODE=false HYBRID_MODEL_PROFILE=legacy HYBRID_CBF_FALLBACK=false .venv/bin/python -m pytest -q tests/test_{allergen_catalog,recommendations,recommendation_stateless,hybrid_recommendations,demo_mode,allergen_verification_sync,import_dataset_csv,import_dataset_relations,foods,reference_data,personalisasi_schema,model_artifact_portability,demo_ml_exploratory,food_statistics,api_security,api_startup,health}.py
.venv/bin/python scripts/audit_csv_reconciliation.py
node --test tests/integration.test.js
DB_CONNECTION=sqlite DB_DATABASE=:memory: vendor/bin/phpunit tests/Feature/AiApiControllerTest.php
```

Dua peringatan deprecasi Starlette (multipart dan AnyIO). Rekonsiliasi dan `git diff --check` lulus di luar jumlah tes. Cakupan: impor CSV ke SQLite memori, perlindungan relasi lama, kesamaan gabungan dengan lembar, satu/banyak/tanpa alergi, ID tidak valid, kategori kosong/ambigu, persetujuan tidak lengkap, status meragukan, filter sebelum ranking, skor asli, fallback, respons kosong, kompatibilitas inferensi artefak RF, API/JS/proxy. Fixture simulasi hanya di tes, bukan bukti ahli. Tidak melakukan uji visual browser, permintaan produksi, atau suite pelatihan. Ketentuan BPOM terkini belum dapat dipastikan. Detail rujukan dan batasan di lampiran sumber.

## Audit sumber akademik daring (2026-12-29)

`NutriRec_Audit_52.csv` memuat 52 pasangan unik, ID makanan/alergen valid, versi `food-v2-demo-PD11-R2`, URL NutriNusa HTTPS, tanggal telaah terisi, dan catatan/cakupan terisi. Hasil kategorisasi: 20 `Tag eksplisit`, 13 `Nama atau uraian`, 19 `Belum pasti`. Cocokannya 42 pasangan `Excel dan CSV`, 10 `Excel saja`, 0 `CSV saja`; tidak ada penghapusan atau perubahan komposisi berdasarkan absennya data online. URL Capcay menunjuk halaman umum; nama katalog memuat variasi Goreng/Kuah (Ayam), sehingga kecocokan varian/porsi belum dipastikan. Penelusuran daring tidak membuktikan resep aktual atau status bebas alergen.

Status dukungan sumber disimpan terpisah lewat migration 0008 (`status_sumber`, `sumber_katalog`, `url_sumber_katalog`, `tanggal_telaah_sumber`, `catatan_sumber`) dan dapat dibaca pada `/api/v1/foods`. Importer `scripts/import_source_audit.py` dry-run-first, menolak pasangan/metadata invalid, transaksi atomik, tidak menyentuh status ahli, dan idempotent. Simulasi DB terisolasi memproses 52 baris, lalu rerun menghasilkan 52 unchanged.

**TECHNICAL REVISION COMPLETE — SOURCE AUDIT SYNC READY; EXPERT/ACTUAL-RECIPE VERIFICATION PENDING.** 52 source-audit rows processed in isolated test only. Zero expert approvals created.
