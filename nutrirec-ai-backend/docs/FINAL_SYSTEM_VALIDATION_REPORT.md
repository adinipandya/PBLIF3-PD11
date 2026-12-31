# Validasi akhir sistem NutriRec AI

## Phase 21 — GO demo PBL dan persiapan Phase 22

Backup logis 0008 tanggal 30 Desember 2026 telah dipulihkan ke MySQL 9.7.4 tanpa jaringan. Struktur, hash data, 111 baris, tiga FK dan 52 metadata cocok. [Bukti pemulihan dan seleksi Git](DEPLOYMENT_READINESS_REPORT.md). [Uji penerimaan](api-handover/END_TO_END_TEST_REPORT.md) lulus pada lima viewport setelah satu pengulangan 503; 15 screenshot lokal di `Laporan/Phase21/` disimpan terpisah dari paket API. Bukan uji perangkat fisik atau jaminan ketersediaan layanan.

Kunci tetap di proxy Laravel. Pemeriksaan kode, bundle, DOM, storage, Git dan paket tidak menemukan bukti paparan kunci yang memerlukan rotasi. Run 002, alpha 0,5, dataset R2 dan kebijakan fallback mengacu pada bukti live Phase 20D; frontend hanya memformat nilai API. Tidak ada deployment, migrasi, impor atau pelatihan baru.

**Phase 20D — GO untuk demo akademik dan handover, 30 Desember 2026.** Railway `cc419d28-7419-4351-afa8-13de6ecc7085` SUCCESS, MySQL 9.7.4 revisi 0008. Data lama cocok dengan backup setelah tes. Katalog: 20 makanan, 11 kategori, 52 pasangan unik. Metadata: 20 Tag eksplisit, 13 Nama atau uraian, 19 Belum pasti. Seluruh 52 tetap Belum diverifikasi. Lima permintaan Hybrid konsisten, Newman 22 permintaan dan 46 asersi tanpa kegagalan, Laravel lokal dengan API Railway lulus pada desktop. [Hasil API](api-handover/LIVE_API_TEST_REPORT.md) · [Hasil browser](api-handover/END_TO_END_TEST_REPORT.md).

## Riwayat sebelum rilis

**Phase 20C — READY FOR PRODUCTION APPROVAL, bukan izin deployment.** Backup logis produksi 0006 terenkripsi AES-256-GCM berhasil dipulihkan pada MySQL 9.7.4 QA terisolasi. Tujuh tabel, 111 baris, hash struktur dan data, PK dan FK cocok. Migrasi hasil restore ke 0008 mempertahankan data aplikasi. Impor QA: 52 ditulis, dry-run ulang 52 tidak berubah dan nol kesalahan. Empat endpoint utama lulus. Produksi tidak dimigrasikan atau diimpor. Image lama hanya mengenali 0006; jangan rollback langsung pada 0008. Akses Keychain lokal dan kesegaran backup wajib diperiksa sebelum rilis. [Prosedur dan bukti](DEPLOYMENT_READINESS_REPORT.md).

Baseline Phase 20A: image API linux/amd64 lulus bersama MySQL 8.4.13 dan 9.7.4. Kedua putaran Newman lulus 22 request dan 46 asersi per putaran. Browser Laravel berhasil memakai API container.

Demo lokal terbukti berjalan. Tidak ada bukti baru yang mengesahkan keamanan makanan. Rilis Railway belum dilakukan. Checksum SHA-256 utama sebelum dan sesudah putaran ini: `5a0cee2f5020f0595da1777c6f8a490392c3782b7ae276a321ef617a94f2a1a1`, revisi 0007, 20 makanan, 52 relasi. Salinan nrqa-zh7sx75r/clone.db menggunakan revisi 0008.

- [Regresi, insiden sebelumnya dan basis data](api-handover/LOCAL_VALIDATION_REPORT.md)
- [Rekonsiliasi](DATASET_RECONCILIATION_REPORT.md) dan [validasi sumber](ALLERGEN_SOURCE_VALIDATION_REPORT.md)
- [Penelusuran kandidat](RECOMMENDATION_DIAGNOSIS.md) dan [inferensi](HYBRID_INFERENCE_VALIDATION.md)
- [Integrasi peramban](END_TO_END_VALIDATION_REPORT.md) dan [kesiapan rilis](DEPLOYMENT_READINESS_REPORT.md)
