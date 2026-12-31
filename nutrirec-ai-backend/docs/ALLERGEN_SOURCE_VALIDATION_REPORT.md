# Validasi sumber alergen — 29 Desember 2026

`NutriRec_Audit_52.csv` memuat 11 kolom, 52 pasangan unik, 20 makanan, 11 jenis alergen dan 20 URL NutriNusa. Semua tanggal telaah tercatat 2026-12-29. SHA-256 sumber dan deployment lokal: `62c58d055c01a067fe4bd666c5f3bb47ce25377d5314e2422e065f4c8dece265`. Pemeriksaan dilakukan tanpa jaringan; halaman daring tidak ditelaah ulang.

ID dan nama makanan, ID dan nama alergen serta versi `food-v2-demo-PD11-R2` cocok dengan salinan SQLite. Himpunan pasangan identik dengan `ALLERGEN_REVIEW_SHEET.csv` dan lembar `Dataset` Excel. URL audit cocok dengan sumber Excel per makanan setelah spasi tepi dihapus. Rincian selisih katalog tersedia di [laporan rekonsiliasi](DATASET_RECONCILIATION_REPORT.md).

| Cakupan | Tag eksplisit | Nama atau uraian | Belum pasti | Jumlah |
|---|---:|---:|---:|---:|
| Excel dan CSV | 19 | 13 | 10 | 42 |
| Excel saja | 1 | 0 | 9 | 10 |
| CSV saja | 0 | 0 | 0 | 0 |
| Total | 20 | 13 | 19 | 52 |

Kedelai pada Nasi Goreng (8, 2) satu-satunya pasangan khusus Excel dengan tag eksplisit. Sembilan lainnya belum pasti. Tag menyatakan penyebutan pada sumber, sedangkan nama atau uraian memberi petunjuk tidak langsung. Keduanya bukan bukti resep penyedia, hasil pemeriksaan kontaminasi silang, persetujuan ahli atau jaminan keamanan. Seluruh 52 relasi tetap `Belum diverifikasi`. Jangan melonggarkan filter berdasarkan `status_sumber`.

## Hasil pemeriksaan impor

- Pembacaan awal salinan pada revisi `0007` menunjukkan lima kolom audit belum tersedia. Importer memeriksa skema sebelum kueri metadata dan menolak skema yang belum siap. Importer tidak menjalankan migrasi.
- Pada pembacaan berikutnya salinan sudah berada di revisi `0008`. Dry-run dengan SQLite `mode=ro`: 52 pasangan, 0 pembaruan, 52 tidak berubah, 0 hilang, 0 galat. Basis data utama tidak diakses. Kedua pembacaan hanya membaca salinan.
- Pada basis data uji terisolasi dengan skema siap, impor 52 pasangan menulis 52 dan pengulangan menghasilkan 52 tidak berubah. Pada skenario 42 pasangan, importer melaporkan 10 pasangan khusus Excel melalui `missing_excel_only` beserta ID dan nama, menulis 42, lalu mencatat 42 tidak berubah saat diulang. Jumlah relasi tetap 42. `support_counts` menghitung seluruh baris audit, termasuk yang tidak ditulis.
- Impor penuh menolak selisih selain himpunan tepat sepuluh pasangan tersebut, pasangan tambahan di DB, duplikat, identitas atau versi tidak cocok dan metadata tidak valid. Kesalahan penulisan membatalkan seluruh pembaruan. Hanya `status_sumber`, `sumber_katalog`, `url_sumber_katalog`, `tanggal_telaah_sumber` dan `catatan_sumber` yang ditulis. Status dan bukti verifikasi tetap terpisah.

Pengujian terarah `tests/test_source_audit_import.py`: 6 lulus. Tidak ada penerapan impor pada salinan oleh pemeriksaan ini.
