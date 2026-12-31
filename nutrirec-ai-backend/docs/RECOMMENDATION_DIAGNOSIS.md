# Diagnosis rekomendasi kosong

Pada target 2, prioritas 1, tanpa alergi, `app/services/makanan_service.py` memanggil `_lolos_alergi` sebelum penilaian. Mode development menolak seluruh menu tanpa bukti yang memadai. `rekomendasi_hybrid` di `app/services/hybrid_service.py` mengembalikan daftar kosong sebelum inferensi. Model yang dapat dimuat tidak membuktikan prediksi berlangsung. Solusi demo ialah memakai konfigurasi demo yang sah pada basis terpisah, bukan mengubah filter development.

Tahap demo: (1) satu permintaan valid; (2) dua referensi cocok; (3) 20 makanan; (4) 20 dengan gizi lengkap; (5) 20 nutrisi valid; (6) 19 setelah pengecualian ID 14; (7) 19 memiliki relasi; (8) 19 lolos tanpa pilihan alergi, dibanding 0 pada mode ketat; (9) 19 skor CBF; (10) 19 kandidat unik; (11) 19 prediksi RF; (12) 19 skor Hybrid diurutkan dan tiga dikirim; (13) tiga kartu dirender. Untuk alergi yang diuji, tidak ada menu dengan bukti negatif memadai. Konflik tercatat ditolak lebih dahulu.

Kedua API membedakan katalog kosong, menu atau gizi tidak layak, semua menu mengandung alergen pilihan, dan bukti tidak cukup. Galat model bukan hasil kosong. Pemeriksaan kategori saja tidak lagi dianggap bukti negatif.

Semua makanan di bawah terdapat dalam katalog, gizi valid dan status seluruh relasinya belum diverifikasi. Sumber menunjukkan jumlah tag/nama/belum pasti; konflik adalah ID alergen khusus Excel. Kelayakan hanya untuk demo tanpa alergi.

| ID | Menu | Sumber | Konflik | Demo | CBF | ML | Hybrid |
|---:|---|---|---|---|---:|---:|---:|
| 1 | Bihun Goreng Sayur | 2/1/0 | — | Lolos | 50.0000 | 61.6648 | 55.8324 |
| 2 | Nasi Uduk | 1/1/2 | — | Lolos | 50.9853 | 70.7701 | 60.8777 |
| 3 | Sup Tahu Telur | 2/0/1 | — | Lolos | 50.1771 | 81.8343 | 66.0057 |
| 4 | Lemper Ayam | 1/2/0 | — | Lolos | 30.1252 | 75.1905 | 52.6579 |
| 5 | Soto Ayam Bening | 1/0/2 | 8 | Lolos | 79.9292 | 79.8851 | 79.9071 |
| 6 | Bakso Sapi Kuah (Tanpa Mie) | 0/1/0 | — | Lolos | 68.7748 | 73.6031 | 71.1890 |
| 7 | Rawon Daging Sapi | 0/1/4 | 2,4,8 | Lolos | 89.3743 | 71.5444 | 80.4593 |
| 8 | Nasi Goreng | 2/1/0 | 2 | Lolos | 60.8078 | 74.7795 | 67.7936 |
| 9 | Ayam Geprek | 1/0/2 | 1 | Lolos | 85.3011 | 81.9280 | 83.6145 |
| 10 | Ayam Bakar Taliwang | 2/0/1 | 2 | Lolos | 100.0000 | 85.9883 | 92.9942 |
| 11 | Ayam Goreng | 1/0/0 | — | Lolos | 70.0638 | 84.4951 | 77.2795 |
| 12 | Bubur Ayam | 2/0/2 | 2 | Lolos | 69.1652 | 72.4519 | 70.8086 |
| 13 | Dendeng Balado Basah | 0/1/0 | — | Lolos | 88.5035 | 71.5569 | 80.0302 |
| 14 | Nasi Putih (Dijual Terpisah) | 0/1/0 | — | Dijual terpisah | — | — | — |
| 15 | Pecel Lele | 1/0/0 | — | Lolos | 75.6856 | 82.7932 | 79.2394 |
| 16 | Sayur Sop | 0/0/1 | 8 | Lolos | 1.3944 | 78.9706 | 40.1825 |
| 17 | Lontong Sayur | 1/2/0 | — | Lolos | 55.6169 | 68.4689 | 62.0429 |
| 18 | Mie Ayam | 1/0/2 | — | Lolos | 62.9181 | 68.8257 | 65.8719 |
| 19 | Nasi Padang Ayam Pop | 1/2/0 | — | Lolos | 41.3749 | 68.6539 | 55.0144 |
| 20 | Capcay Goreng / Kuah (Ayam) | 1/0/2 | 2 | Lolos | 67.9331 | 79.6107 | 73.7719 |
