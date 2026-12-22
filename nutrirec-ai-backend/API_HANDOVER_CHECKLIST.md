# Checklist Handover API ke Tim UI

- [ ] Pastikan API lokal/lingkungan yang disetujui hidup; cek `/health`, `/ready`, dan `/docs`.
- [ ] Pastikan `NUTRIREC_API_BASE_URL` diarahkan ke URL aktual, bukan URL contoh Phase 8.
- [ ] Simpan `NUTRIREC_API_KEY` hanya pada environment backend Laravel/server.
- [ ] Muat target, prioritas, dan alergen dari `/api/v1/reference-data`.
- [ ] Tampilkan menu dari `/api/v1/foods`; detail menggunakan `/api/v1/foods/{id_makanan}`.
- [ ] Kirim request hybrid sesuai schema dan aturan alergi.
- [ ] Tangani hasil 0–3 kandidat, HTTP 400/401/422/503, koneksi dan timeout.
- [ ] Hormati `metode_digunakan`, `fallback_digunakan`, dan `skor_ml=null` pada fallback.
- [ ] Tampilkan `peringatan` demo; jangan klaim rekomendasi aman untuk alergi.
- [ ] Uji kontrak di staging lokal bersama tim UI; integrasi Laravel belum diuji end-to-end.
- [ ] Jangan gunakan history DELETE dari UI publik tanpa proteksi aplikasi yang memadai.
- [ ] Catat versi API/OpenAPI yang diuji dan perubahan response.

## Batasan saat handover

Kandidat RF Phase 5 run 002 bersifat eksploratif dan hanya diizinkan untuk uji
lokal terisolasi. Jangan mengirim model ke GitHub/host eksternal tanpa persetujuan
terpisah. Informasi alergen belum diverifikasi; mode non-demo saat ini dapat
menghasilkan nol kandidat.
