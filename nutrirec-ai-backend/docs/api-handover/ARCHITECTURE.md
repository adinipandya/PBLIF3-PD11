# Arsitektur layanan rekomendasi

## Skema MySQL revision 0008

Snapshot setelah deployment: `alembic_version` (1), `target_kalori` (3), `prioritas_nutrisi` (4), `makanan` (20), `informasi_gizi` (20), `alergen` (11) dan `kandungan_alergen` (52). Tiga FK menghubungkan `informasi_gizi.id_makanan` ke makanan dan pasangan `kandungan_alergen.id_makanan` serta `id_alergen` ke makanan dan alergen. Tidak ada tabel riwayat rekomendasi pada skema ini.

Kolom `status_sumber`, `sumber_katalog`, `url_sumber_katalog`, `tanggal_telaah_sumber` dan `catatan_sumber` menjelaskan audit sekunder, bukan `status_verifikasi`. Dari 52 pasangan unik, 19 belum pasti dan seluruh 52 belum diverifikasi ahli. Jangan menyimpulkan makanan aman dari tidak adanya relasi.

## Alur permintaan

```text
Peramban (tanpa kunci)
  └─ Laravel: /ai/reference-data dan /ai/recommendations/hybrid
       └─ AiApiController dan HTTP Client (X-API-Key, HTTPS jarak jauh)
            └─ FastAPI /api/v1
                 ├─ Basis data: referensi, katalog, gizi, relasi dan bukti
                 ├─ Validasi preferensi dan penyaringan kandidat bersama
                 ├─ CBF: pemeringkatan berdasarkan gizi
                 └─ Hybrid: Random Forest run 002 dan penggabungan skor
```

Postman mengakses FastAPI langsung. `/health` memeriksa proses; `/ready` memeriksa koneksi basis data. Keduanya tidak menguji pemuatan artefak. Layanan Hybrid terpisah dari layanan CBF lama. Endpoint CBF dalam koleksi menggunakan server Hybrid yang sama.

Penyaringan dilakukan **sebelum** pemeringkatan. Mode demo hanya melonggarkan syarat verifikasi untuk permintaan tanpa alergi. Relasi kosong, ganda atau beririsan dengan alergen pilihan tidak lolos. Untuk profil alergi, bukti harus memenuhi syarat dan mencakup pilihan. Metadata sumber tidak memberi izin otomatis.

Jika tidak ada kandidat, API mengembalikan hasil kosong sebelum inferensi. Jika ada, Hybrid menilai kandidat yang lolos dan mengambil maksimal tiga setelah pengurutan, bukan hanya mengurutkan ulang tiga hasil endpoint CBF. Fallback eksplisit bila diaktifkan tetap memakai hasil penyaringan. [Kontrak skor](MODEL_CARD.md).
