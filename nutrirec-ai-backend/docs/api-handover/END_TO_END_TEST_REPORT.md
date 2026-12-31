# Integrasi Laravel dan FastAPI

## Phase 21 — penerimaan responsif, 30 Desember 2026

Chrome melalui Playwright, Laravel lokal dengan API Railway. Viewport dalam piksel CSS, sentuhan diemulasi pada ponsel dan tablet, bukan perangkat fisik. Tiap baris menguji satu profil tanpa alergi, bukan seluruh kombinasi.

| Viewport | Kalori / prioritas | Urutan visual | Hasil |
|---|---|---|---|
| 375 × 812 | Sedang / Protein | 1–2–3 | PASS |
| 390 × 844 | Rendah / Karbohidrat | 1–2–3 | PASS |
| 430 × 932 | Tinggi / Lemak | 1–2–3 | PASS |
| 768 × 1024 | Sedang / Seimbang | 2–1–3 | PASS setelah mengulang referensi 503 |
| 1366 × 768 | Sedang / Protein | 2–1–3 | PASS |

Beranda sampai hasil, informasi alergen, refresh tanpa POST baru, Personalisasi Ulang, kembali, Selesai dan akses hasil tanpa sesi lulus. Selesai menghapus state rekomendasi; `/hasil` tanpa state kembali ke `/kalori`. Nama, empat nilai gizi dan satu Score per kartu cocok dengan respons proxy. Kartu pertama ditandai terbaik. Telur pada 375 dan Telur + Kedelai pada 1366 menghasilkan daftar kosong sesuai filter. Tidak ada galat JavaScript pada alur yang lulus. Pemeriksaan DOM, penyimpanan browser dan header permintaan tidak mendeteksi kunci API.

Tidak terdeteksi overflow horizontal atau pemotongan pada elemen teks yang diukur. Konten panjang digulir vertikal. Saat animasi awal, area sentuh tombol alergi kedua yang masih transparan sempat bertumpuk hingga 9 px pada ponsel. Setelah perbaikan CSS dan build Vite, pengukuran 95 frame per viewport menunjukkan jarak minimum 16 px. Tes terarah terpisah: 4 JavaScript, 5 PHPUnit (10 asersi), 4 pytest lulus untuk kasus termasuk timeout, galat, input tidak konsisten dan fallback. Tidak ada injeksi kegagalan pada Railway.

## Phase 20D — Laravel lokal dan API Railway, 30 Desember 2026

PASS pada desktop 1440×900. Beranda, Sedang, Protein, tanpa alergi, hasil: dari kiri ke kanan Ayam Geprek 83.61, Ayam Bakar Taliwang 92.99, Rawon Daging Sapi 80.46 (2–1–3). Personalisasi Ulang dengan Telur dan Kedelai menghasilkan HTTP 200 dan halaman tanpa rekomendasi karena bukti katalog tidak cukup. Selesai kembali ke beranda. Mobile tidak diuji ulang pada API live.

## Phase 20A — image Docker aktual

Laravel dengan konfigurasi sementara mengakses API linux/amd64 melalui loopback dan MySQL 8.4.13 di container terpisah. Lima alur Playwright berhasil: tanpa alergi pada 1440×900, 768×1024 dan 390×844, lalu alergi [6] dan [6,1]. Semua POST HTTP 200. Desktop 2–1–3, tablet dua kolom, ponsel 1–2–3. Score 92,99 / 83,61 / 80,46. Dua profil alergi menampilkan alasan bukti tidak cukup. Selesai kembali ke beranda. Percobaan pertama timeout saat klik Lanjut; pengulangan menunggu halaman dan memicu klik DOM pada tombol aktif. Tidak menguji ulang posisi sentuh tombol tersebut. Bukan pengujian browser produksi.

Pengujian lanjutan pada MySQL 9.7.4 dan API linux/amd64 menggunakan klik Playwright langsung pada tombol Lanjut setelah menunggu navigasi. Desktop 1440×900 dan mobile 390×844 berhasil dari beranda hingga Selesai dengan tiga skor yang sama. Tidak diperlukan perubahan desain.

## Baseline SQLite

Laravel di loopback port 18761 menggunakan FastAPI port 18762, token sementara di server dan salinan SQLite 0008. Log upstream menunjukkan panggilan referensi dan Hybrid. Token tidak ditemukan pada log kedua server atau aset JavaScript hasil build. Ini bukan pengujian Railway.

Alur Beranda, Kalori Sedang, Protein, tanpa alergi, Hasil dan Selesai berhasil pada 1440×900, 1366×768, 768×1024, 390×844 dan 360×800. Tidak ada luapan horizontal pada hasil. Desktop berurutan 2–1–3; tablet dua kolom; ponsel 1–2–3 dari atas. Skor 92,99; 83,61; 80,46 cocok dengan pembulatan API. Ikon informasi membuka peringatan. Tidak ada galat JavaScript pada putaran normal.

Pilihan satu bahan dan gabungan ID 6 dan 1 menghasilkan halaman kosong dengan alasan keterbatasan bukti. Personalisasi ulang berfungsi. Simulasi HTTP 503 pada pilihan menampilkan tombol coba lagi; respons Hybrid tidak sesuai skema ditolak. Spinner terlihat. Klik ulang ganda mengirim satu POST; muat ulang mempertahankan tiga kartu. Selesai menghapus kunci personalisasi sessionStorage. CSRF menggunakan sesi web, bukan tabel riwayat rekomendasi. Uji timeout ditangani pada tes JavaScript, bukan pengukuran timeout langsung di peramban.
