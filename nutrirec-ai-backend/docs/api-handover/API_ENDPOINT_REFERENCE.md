# Referensi delapan endpoint FastAPI

Gunakan `{{base_url}}` langsung pada root API, tanpa awalan `/api/v1` tambahan. Kirim JSON untuk POST. Kolom kunci berarti FastAPI meminta `X-API-Key`. Akses positif endpoint terlindungi pada production **tidak diuji ulang** untuk persiapan handover ini.

| Metode | Jalur | Kunci | Isi respons |
|---|---|---|---|
| GET | `/health` | Tidak | `status="ok"`, `aplikasi`, `versi`, `lingkungan`; hanya proses. |
| GET | `/ready` | Tidak | `status="ready"`, `database="connected"`; bukan uji model. |
| GET | `/api/v1/reference-data` | Ya | Array `target_kalori` (`id_target`, `nama_kategori`), `prioritas_nutrisi` (`id_prioritas`, `nama_prioritas`), `alergen` (`id_alergen`, `nama_alergen`). |
| GET | `/api/v1/foods` | Ya | `total` sama dengan panjang `items`; tiap elemen objek makanan. |
| GET | `/api/v1/foods/{id_makanan}` | Ya | Satu objek makanan langsung, bukan pembungkus `items`. ID tidak ditemukan: 404. |
| GET | `/api/v1/foods/statistics` | Ya | `total_makanan`, `makanan_dengan_informasi_gizi`, `makanan_tanpa_informasi_gizi`, `kelompok_kalori`, `data_alergen` (`total_relasi`, `status_verifikasi`, `catatan`). |
| POST | `/api/v1/recommendations/content-based` | Ya | Pembanding berbasis konten (CBF), `mode="prototipe"`, `versi_aturan`. |
| POST | `/api/v1/recommendations/hybrid` | Ya | Rekomendasi utama, `mode="hybrid_eksploratif"`, `versi_model`, `versi_dataset`, `metode_digunakan`, `fallback_digunakan`, `alpha`. |

## Makanan dan relasi

Makanan memuat `id_makanan` (integer), `nama_makanan`, `deskripsi_porsi`, `sumber_data`, `versi_dataset` (teks), `berat_porsi_gram`, `kelompok_kalori`, `label_prioritas` (teks atau null), `informasi_gizi` (objek atau null) dan `alergen` (array). Gizi per porsi: `kalori` (kkal), `protein`, `karbohidrat`, `lemak` (gram). Desimal gizi dan berat dikirim sebagai **string**, bukan skor.

Relasi memuat `id_alergen`, `nama_alergen`, `status_verifikasi`, serta `bahan_penyebab`, `status_sumber`, `sumber_katalog`, `url_sumber_katalog`, `tanggal_telaah_sumber` (YYYY-MM-DD) dan `catatan_sumber` yang dapat bernilai null. [Makna sumber dan batas verifikasi](DATASET_INFORMATION.md).

## Permintaan kedua POST

```json
{"target_kalori_id":2,"prioritas_id":1,"status_alergi":true,"alergen_ids":[1,2]}
```

`target_kalori_id` dan `prioritas_id` masing-masing satu integer positif dari referensi. `status_alergi` boolean. Kirim `alergen_ids` sebagai array integer positif unik: kosong jika `false`, minimal satu jika `true`. FastAPI memakai `[]` jika daftar tidak dikirim; proksi Laravel mewajibkan kolom tersebut.

## Respons rekomendasi

- `jumlah_kandidat` sama dengan panjang `kandidat` (0–3). `pesan_kosong` berisi teks jika kosong, selain itu null. Tampilkan `peringatan`. Hasil kosong bukan kegagalan HTTP.
- Kandidat memuat ID, nama, deskripsi dan berat porsi seperti makanan; empat kolom gizi berada langsung di kandidat. `skor_content_based` angka 0–100. CBF juga mengirim `skor_kalori` dan `skor_prioritas` (0–1).
- Hybrid menambahkan `skor_ml` (angka 0–100 atau null saat fallback) dan `skor_hybrid` (angka 0–100). `alpha` angka 0–1. [Rumus dan mode cadangan](MODEL_CARD.md).
- Peringkat adalah posisi array mulai 1. Skor utama menurun, jika sama `id_makanan` menaik. Jangan urutkan kembali setelah pembulatan.

`openapi.json` dalam paket disinkronkan dengan production saat handover; tetap periksa `/openapi.json` pada instans tujuan untuk perubahan kontrak. Versi dataset aktual dibaca dari response, bukan disimpulkan dari dokumen.
