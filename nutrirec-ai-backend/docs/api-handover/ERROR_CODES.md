# Kode respons dan tindakan klien

| HTTP | Konteks | Tindakan |
|---:|---|---|
| 200 | Sukses, termasuk `jumlah_kandidat=0`. | Tampilkan `peringatan` dan, jika kosong, `pesan_kosong`. Jangan membuat kandidat sendiri. |
| 400 | ID referensi positif tidak dikenal atau kategori tidak berlaku. | Muat ulang referensi dan perbaiki pilihan. |
| 401 | `X-API-Key` hilang atau salah pada rute terlindungi. | Periksa konfigurasi server, jangan meminta kunci dari pengguna. |
| 404 | `id_makanan` tidak ditemukan. | Ambil ID dari daftar terbaru. |
| 422 | Kolom wajib hilang, ID tidak positif, alergen duplikat, `true` dengan `[]` atau `false` dengan daftar terisi. | Perbaiki masukan, jangan hapus batasan alergi secara otomatis. |
| 500 | Perhitungan skor gagal. | Tampilkan pesan umum dan laporkan tanpa data sensitif. |
| 502 | Proksi menerima respons tidak valid atau kegagalan lain dari layanan tujuan. | Jangan tampilkan respons mentah atau skor parsial. |
| 503 | `/ready` mengembalikan `not_ready` dan `disconnected`, atau akses, basis data atau model tidak siap. | Pertahankan pilihan, tawarkan coba lagi. |

Koleksi memeriksa status FastAPI langsung. `detail` dapat berupa teks atau daftar kesalahan validasi; jangan bergantung pada isi literal. Laravel mengembalikan `message` yang disanitasi: 422 tetap 422, 401 dan galat 5xx dari layanan serta kegagalan koneksi menjadi 503, kegagalan lain seperti 400 menjadi 502. Jangan mencatat header atau masukan pribadi.
