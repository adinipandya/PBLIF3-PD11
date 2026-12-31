# Informasi dataset dan keterbatasan katalog

Profil demo run 002 menggunakan `food-v2-demo-PD11-R2`. Baca `versi_dataset` dari makanan dan respons Hybrid. Versi bukan jaminan jumlah entri, kebenaran gizi atau kelayakan medis. Paket serah terima tidak menyertakan salinan basis data, survei mentah, identitas responden, pembagian data latih atau artefak model.

Snapshot lokal: data sekunder NutriNusa, 20 makanan. CSV berisi 42 pasangan, sedangkan Excel untuk seed dan salinan SQLite berisi 52. Sepuluh tambahan khusus Excel terdiri dari Kedelai pada Nasi Goreng (tag eksplisit) dan sembilan belum pasti. Sayur Sop tanpa relasi pada CSV tidak berarti bebas alergen. Audit daring mencatat 20 tag eksplisit, 13 nama atau uraian, 19 belum pasti. Tidak ada perubahan gizi atau pelatihan ulang.

## Hitung dari instans yang diuji

1. Pada `GET /api/v1/foods`, cocokkan `total` dengan panjang `items`. Jumlahkan panjang semua array `alergen` untuk memperoleh jumlah relasi, bukan jumlah jenis alergen atau jumlah makanan unik.
2. Pada `GET /api/v1/foods/statistics`, cocokkan `total_makanan` dengan `total`, jumlah semua kelompok kalori, serta jumlah makanan dengan dan tanpa informasi gizi. Cocokkan `data_alergen.total_relasi` dengan jumlah relasi dan jumlah seluruh nilai `data_alergen.status_verifikasi`.
3. Gunakan respons pada putaran yang sama. Jika katalog berubah di tengah pengujian, ulangi pembacaan. Jangan menetapkan jumlah tetap atau mengasumsikan ada maupun tidak ada persetujuan.

## Audit sumber bukan verifikasi ahli

`status_sumber` menggambarkan dukungan referensi sekunder NutriNusa: `Tag eksplisit`, `Nama atau uraian`, atau `Belum pasti`. `sumber_katalog`, `url_sumber_katalog`, `tanggal_telaah_sumber` dan `catatan_sumber` menelusuri asal informasi. Metadata boleh null. Jumlah pasangan pada berkas audit historis bukan jumlah wajib pada server aktif.

`status_verifikasi` terpisah dari `status_sumber`. `Diperiksa pengelola` tidak sama dengan `Terverifikasi` oleh ahli. Bukti keberadaan bahan tertentu tidak membuktikan ketiadaan bahan lain. Jangan menyimpulkan kelayakan dari label, nama menu, tautan sumber, atau relasi kosong. Komposisi, varian porsi dan kontaminasi silang dapat berbeda.

Pada `APP_ENV=demo` dengan `DEMO_MODE=true`, profil tanpa alergi dapat menggunakan relasi yang belum diverifikasi dengan peringatan. Pengecualian ini tidak berlaku bagi pengguna yang menyatakan alergi. Jika bukti tidak mencakup batasan pilihan, kandidat disaring. Ekspektasi kosong untuk `[1]` dan `[1,2]` berlaku pada data uji, bukan larangan permanen bagi semua katalog. Jangan mengubah pilihan pengguna atau menambahkan hasil buatan.
