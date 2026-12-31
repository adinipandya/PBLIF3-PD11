# Integrasi lokal Laravel dan FastAPI

## Phase 20A — image Docker aktual

Laravel dengan konfigurasi sementara mengakses API linux/amd64 melalui loopback dan MySQL 8.4.13 di container terpisah. Lima alur Playwright berhasil: tanpa alergi pada 1440×900, 768×1024 dan 390×844, lalu alergi [6] dan [6,1]. Semua POST HTTP 200. Desktop 2–1–3, tablet dua kolom, ponsel 1–2–3. Score 92,99 / 83,61 / 80,46. Dua profil alergi menampilkan alasan bukti tidak cukup. Selesai kembali ke beranda. Percobaan pertama timeout saat klik Lanjut; pengulangan menunggu halaman dan memicu klik DOM pada tombol aktif. Tidak menguji ulang posisi sentuh tombol tersebut. Bukan pengujian browser produksi.

Pengujian lanjutan pada MySQL 9.7.4 dan API linux/amd64 menggunakan klik Playwright langsung pada tombol Lanjut setelah menunggu navigasi. Desktop 1440×900 dan mobile 390×844 berhasil dari beranda hingga Selesai dengan tiga skor yang sama. Tidak diperlukan perubahan desain.

## Baseline SQLite

Laravel di loopback port 18761 menggunakan FastAPI port 18762, token sementara di server dan salinan SQLite 0008. Log upstream menunjukkan panggilan referensi dan Hybrid. Token tidak ditemukan pada log kedua server atau aset JavaScript hasil build. Ini bukan pengujian Railway.

Alur Beranda, Kalori Sedang, Protein, tanpa alergi, Hasil dan Selesai berhasil pada 1440×900, 1366×768, 768×1024, 390×844 dan 360×800. Tidak ada luapan horizontal pada hasil. Desktop berurutan 2–1–3; tablet dua kolom; ponsel 1–2–3 dari atas. Skor 92,99; 83,61; 80,46 cocok dengan pembulatan API. Ikon informasi membuka peringatan. Tidak ada galat JavaScript pada putaran normal.

Pilihan satu bahan dan gabungan ID 6 dan 1 menghasilkan halaman kosong dengan alasan keterbatasan bukti. Personalisasi ulang berfungsi. Simulasi HTTP 503 pada pilihan menampilkan tombol coba lagi; respons Hybrid tidak sesuai skema ditolak. Spinner terlihat. Klik ulang ganda mengirim satu POST; muat ulang mempertahankan tiga kartu. Selesai menghapus kunci personalisasi sessionStorage. CSRF menggunakan sesi web, bukan tabel riwayat rekomendasi. Uji timeout ditangani pada tes JavaScript, bukan pengukuran timeout langsung di peramban.
