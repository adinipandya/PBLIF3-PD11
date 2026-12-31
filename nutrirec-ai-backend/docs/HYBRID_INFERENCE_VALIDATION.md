# Validasi inferensi Hybrid

Random Forest eksploratif Phase 5 run 002: 200 pohon, 18 fitur, kelas 1–4. Lima berkas bundle identik dengan sumber. Model dan praproses dimuat tanpa pelatihan ulang. Dua belas kombinasi target dan prioritas menghasilkan tiga kandidat terurut. Sepuluh pengulangan Sedang/Protein konsisten pada toleransi absolut 1e-10, bukan identik byte demi byte. CBF mandiri: ID 10, 7, 13. Hybrid: 10, 9, 7.

Pemeriksaan independen 19 menu menggunakan porsi energi protein 4P/(4P+4K+9L), min–maks atas 19 menu, dan skor kalori Sedang maksimum dalam 300–500 kkal dengan penalti jarak/200 dibatasi 0–1. CBF = 50 × (skor kalori + skor prioritas); ML = 100 × (Σ kelas × probabilitas − 1)/3; Hybrid = (CBF + ML)/2. ID 10: (100 + 85,98831749)/2 = 92,99415875. Ketiga skor teratas cocok dengan HTTP dalam 1e-8. Rincian tersedia pada [diagnosis](RECOMMENDATION_DIAGNOSIS.md). Untuk Seimbang, komponen Hybrid hanya memakai kecocokan kalori, berbeda dari CBF mandiri.

Kegagalan pemuatan model tersimulasi menghasilkan 503 saat fallback nonaktif. Fallback eksplisit dan kelayakan alergi positif diuji dengan fixture terpisah. Tidak ada fixture pada katalog. Metrik tersimpan akurasi/F1 makro tetap/MAE: RF 0,27885/0,13017/0,77885; Dummy 0,46635/0,15902/0,53365. RF kalah pada ketiganya. Skor bukan probabilitas keberhasilan atau bukti manfaat klinis.
