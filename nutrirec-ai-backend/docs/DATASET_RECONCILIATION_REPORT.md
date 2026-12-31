# Rekonsiliasi dataset makanan — 29 Desember 2026

**Temuan sebelum sinkronisasi:** CSV deployment lokal menandai seluruh 20 makanan `Terverifikasi`, sedangkan CSV sumber dan kedua Excel menandainya `Belum diverifikasi`. Hanya kolom `STATUS ALERGEN` yang berbeda di antara kedua CSV. Jangan gunakan label lama sebagai bukti persetujuan. Gunakan CSV sumber untuk memperbaiki salinan deployment dan periksa kembali hash setelah penyalinan. Pemeriksaan ini tidak mengubah katalog atau Railway.

## Sidik berkas sebelum sinkronisasi

Katalog sumber berada di `data/`, salinan lokal `NutriRec-AI-Railway-Hybrid` di `deployment/catalog/`. Berkas audit berada di `nutrirec-ai-backend/docs/` masing-masing proyek.

| Berkas | Lokasi | SHA-256 |
|---|---|---|
| `Dataset_makanan.xlsx` | Keduanya, identik dengan `Dataset_makanan.sha256` | `6269615f44db0b819fa9e85e47a75c1d2ae32436a2a84ff858887dd5939cb02c` |
| `DatasetMakanan.csv` | Sumber | `1b4b2c630594d68f9ef6a66137bb8f595190da3fee57b7d16d8b9ff6439c21af` |
| `DatasetMakanan.csv` | Deployment lokal | `b1bb66808c85032187432cf02a4155258813a7a3ee8c9c35614bba5ce35345e5` |
| `NutriRec_Audit_52.csv` | Keduanya | `62c58d055c01a067fe4bd666c5f3bb47ce25377d5314e2422e065f4c8dece265` |

## Perbandingan berdasarkan ID

Pada versi `food-v2-demo-PD11-R2`, lembar `Dataset` Excel (sumber model) dan CSV operasional berisi 20 ID dan nama yang sama. Kalori, karbohidrat, lemak, protein, porsi, kelompok kalori, tiga persentase energi dan prioritas nutrisi cocok setelah normalisasi koma desimal dan persentase. `SUMBER DATA` dan `CATATAN VERIFIKASI` hanya tersedia di Excel. Tidak perlu mengubah nilai gizi atau melatih ulang model.

Pisahkan `ALERGEN TERCATAT` dengan titik koma, buang spasi tepi, samakan kapitalisasi dan kecualikan penanda `tidak teridentifikasi` pada ID 16. CSV memuat 42 pasangan pada 19 makanan; Excel memuat 52 pada 20 makanan. Ada 11 jenis alergen, 42 pasangan bersama, 0 khusus CSV dan 10 khusus Excel pada 8 makanan.

| ID | Makanan | Alergen hanya di Excel (ID) |
|---:|---|---|
| 5 | Soto Ayam Bening | Kacang-kacangan (8) |
| 7 | Rawon Daging Sapi | Kedelai (2), Kelapa (4), Kacang-kacangan (8) |
| 8 | Nasi Goreng | Kedelai (2) |
| 9 | Ayam Geprek | Telur (1) |
| 10 | Ayam Bakar Taliwang | Kedelai (2) |
| 12 | Bubur Ayam | Kedelai (2) |
| 16 | Sayur Sop | Kacang-kacangan (8) |
| 20 | Capcay Goreng / Kuah (Ayam) | Kedelai (2) |

## Hasil sinkronisasi lokal

CSV deployment lama dicadangkan, kemudian diganti dengan salinan identik CSV sumber (SHA-256 `1b4b2c630594d68f9ef6a66137bb8f595190da3fee57b7d16d8b9ff6439c21af`). Excel, model dan data penelitian asli tidak diubah. Sayur Sop tetap tidak memiliki pasangan CSV; pada Excel terdapat catatan Kacang-kacangan yang belum pasti.

## Keputusan

Salinan SQLite yang dibaca dengan `mode=ro` memuat 52 pasangan sesuai Excel dan audit, bukan 42. Pertahankan seluruh relasi yang ada demi penyaringan konservatif. Jangan menghapus sepuluh relasi berdasarkan ketidakhadiran di CSV atau menambahkannya otomatis ke basis data 42 relasi. Ketiadaan catatan bukan bukti bebas alergen. Perubahan komposisi memerlukan peninjauan terpisah. Lihat [validasi sumber](ALLERGEN_SOURCE_VALIDATION_REPORT.md).
