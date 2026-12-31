# Kartu model — Hybrid akademik run 002

- Profil `phase5_run_002`, `versi_model="Random Forest:pd11-phase5-rf-exploratory-002"`, 200 pohon, 18 fitur masukan. Dataset demo `food-v2-demo-PD11-R2`.
- Tujuan: mengurutkan kandidat yang lolos penyaringan untuk demo penelitian. Bukan model produksi, diagnosis, saran medis, atau bukti keamanan alergi.
- CBF menilai kesesuaian kalori dan prioritas nutrisi. Random Forest memprediksi distribusi rating ordinal 1–4. Nilai harapan rating dinormalisasi: `skor_ml = 100 × (E[rating] − 1) / 3`.
- `skor_hybrid = alpha × skor_content_based + (1 − alpha) × skor_ml`. Run 002 memakai `alpha=0.5`; bobot ini belum terbukti optimal. Ketiga skor adalah angka 0–100, bukan probabilitas. Gunakan toleransi absolut `1e-6` saat menguji rumus, bukan kesamaan angka pecahan secara persis.
- Urutkan di server berdasarkan skor Hybrid menurun, lalu `id_makanan` menaik jika seri. Ambil maksimal tiga ID unik. Klien mempertahankan urutan tersebut, bukan mengurutkan ulang berdasarkan ML atau nilai yang dibulatkan.

## Menafsirkan hasil

Hybrid penuh memiliki `metode_digunakan="hybrid"`, `fallback_digunakan=false` dan `skor_ml` numerik untuk setiap kandidat. Jika `kandidat=[]`, versi model dapat dikirim tanpa menjalankan inferensi. Bukti positif membutuhkan kandidat nyata. Jika `metode_digunakan="content_based_fallback"` dan `fallback_digunakan=true`, `skor_ml=null` serta `skor_hybrid=skor_content_based`. Ini bukan keberhasilan uji Hybrid penuh.

## Batas evaluasi

Metrik klasifikasi historis run 002: akurasi 0,2788, macro-F1 0,1302, MAE 0,7788. Pembanding dummy lebih baik pada ketiganya (0,4663; 0,1590; 0,5337). Angka tersebut bukan metrik pemeringkatan; jangan menggabungkan hasil eksperimen lain atau mengklaim keunggulan umum. Pengujian ulang historis mencatat urutan ID yang sama dengan selisih skor maksimum `1.4210854715202004e-14` pada tiga respons. Itu bukan jaminan hasil katalog lain.

Paket ini tidak menyertakan artefak model dan tidak mengizinkan distribusi ulang artefak atau data penelitian mentah.
