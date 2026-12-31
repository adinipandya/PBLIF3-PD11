# Kesiapan deployment akademik

## Phase 21 — pemulihan pascarilis 0008

Backup privat `~/NutriRec-Backups/Phase21/nutrirec_hybrid_demo-20261230T075537Z-dfe83e.sql.aesgcm`, 53.992 byte. SHA-256 `d69c5e4e757fb9322c2e89cbaae36b5738368ef531dfd8d7098081f1331d461d`. AES-256-GCM dengan item Keychain baru, direktori 0700, berkas 0600. Dari backend jalankan `.venv/bin/python "$HOME/NutriRec-Backups/Phase21/verify_restore.py"`. Untuk latihan lokal ikuti prosedur container kosong Phase 20C dengan helper Phase21 dan label `nutrirec.restore=phase21`, bukan helper lama. Jangan gunakan untuk restore produksi.

Snapshot baca konsisten sebelum dan sesudah dump serta hasil restore Docker tanpa jaringan identik: MySQL 9.7.4, tujuh tabel InnoDB, 111 baris, DDL dan hash data cocok, tiga FK tanpa yatim. Revision 0008 dan 52 pasangan unik dengan sumber 20/13/19 tetap ada. Container QA dibersihkan. Backup 0006 dan 0008 lolos verifikasi terpisah. Keduanya memerlukan akses Keychain masing-masing.

## Phase 20D — production SUCCESS, 30 Desember 2026

Satu deployment dari `NutriRec-AI-Railway-Hybrid` ke `nutrirec-ai` / `production` / `nutrirec-ai-hybrid-api` berhasil: `cc419d28-7419-4351-afa8-13de6ecc7085`. Target privat `nutrirec-ai-hybrid-mysql`, skema `nutrirec_hybrid_demo`. Backup Phase 20C lolos SHA-256 dan AES-GCM melalui Keychain. Restore baru tanpa jaringan cocok dengan produksi 0006: DDL tujuh tabel dan 111 baris termasuk revisi. Selisih awal pada konversi teks deskripsi porsi tidak muncul pada perbandingan byte asli dan hash serialisasi biner.

Log startup mengonfirmasi 0006 ke 0007 lalu 0008 dan `/ready` 200. Lima kolom sumber tersedia. Hash CSV dan importer di server cocok dengan runtime yang diuji. Dry-run: 52/52 pasangan, 52 pembaruan, tanpa selisih. Satu apply menulis 52; dry-run akhir 52 unchanged, 0 updates, 0 errors. Hash kolom lama enam tabel aplikasi tetap cocok setelah migrasi, impor dan pengujian live. Tidak ada reset atau seed ulang. [Bukti live](api-handover/LIVE_API_TEST_REPORT.md).

Bagian berikut merupakan riwayat dan prosedur rilis 0006 ke 0008 yang sudah selesai, bukan instruksi untuk mengulangnya. Backup 0006 bukan snapshot pascaimpor. Jangan jalankan image lama langsung pada 0008; pemulihan produksi memerlukan persetujuan terpisah.

| Kelompok | Keputusan |
|---|---|
| A — runtime | Sinkronisasi selektif API, layanan, repositori, aturan, importer dan snapshot handover dengan cadangan per berkas. |
| B — khusus deployment | Pertahankan requirements runtime, Dockerfile.hybrid, entrypoint, ignore dan konfigurasi model. |
| C — pengembangan | Jangan sertakan basis data, lingkungan virtual, kredensial, survei, cache atau skrip cadangan. |
| D — konflik | CSV lama memuat 20 label keliru. Gunakan CSV sumber 42 pasangan dan seed Excel 52, tanpa mengganti model. |
| E — nonruntime | Handover terpisah dari image. |

Phase 20A: build dan startup Docker aktual linux/amd64 berhasil. Isi COPY cocok dengan sumber kecuali pin dependency khusus deployment; `pip check` lulus. MySQL 8.4.13 diuji dari kosong. MySQL 9.7.4 amd64 sesuai digest Railway diuji dari skema 0007 kosong ke 0008, bukan salinan data produksi. Kedua pengujian memakai seed Excel dan audit terpisah. Restart API mempertahankan 52 relasi. [Bukti pengujian](api-handover/LOCAL_VALIDATION_REPORT.md).

Untuk mengulang pengujian target dari backend utama dengan Docker Desktop, gunakan digest publik yang diperiksa pada 30 Desember 2026. Periksa kembali digest bila deployment DB berubah. Jangan hapus image yang sudah ada sebelum QA.

```sh
export QA_MYSQL_DIGEST=sha256:2649e23cc0ddb47550b1d4159662390e43a2326a190ae40365479ef94bded9c0
docker pull --platform linux/amd64 "mysql@$QA_MYSQL_DIGEST"
.venv/bin/python scripts/qa_hybrid_docker.py
unset QA_MYSQL_DIGEST
```

Tanpa digest, skrip memakai MySQL 8.4. `QA_INTERACTIVE=1` membuka API hanya pada loopback dengan port acak hingga Enter untuk pengujian eksternal. Tanpa mode ini jaringan internal tidak memublikasikan port.

## Langkah operator setelah izin

1. Verifikasi cakupan izin distribusi, termasuk CSV katalog dan audit. Pastikan Docker daemon aktif. Dari root deployment jalankan `docker build -f nutrirec-ai-backend/Dockerfile.hybrid -t nutrirec-hybrid:qa .` lalu uji image dengan DB demo disposable, autentikasi, restart dan koleksi.
2. Untuk SQLite utama hanya setelah persetujuan dan backup: dari direktori backend pastikan target absolut `nutrirec-dev.db` benar, gunakan `export DATABASE_URL="sqlite:///$PWD/nutrirec-dev.db"`, lalu `.venv/bin/python -m alembic current` dan `.venv/bin/python -m alembic upgrade head`. Jalankan `.venv/bin/python scripts/import_source_audit.py --dry-run`. Berhenti jika target, versi, 52 pasangan atau jumlah galat tidak sesuai. Setelah tinjauan, jalankan `.venv/bin/python scripts/import_source_audit.py --apply` lalu ulangi dry-run. Harus 52 tidak berubah. Jangan gunakan basis utama untuk demo.
3. Sebagai pengganti build manual pada langkah 1, dari direktori backend proyek utama jalankan `.venv/bin/python scripts/qa_hybrid_docker.py`. Skrip memakai jaringan internal, MySQL 8.4, volume dan akun acak, tanpa port publik. Tag QA yang sudah ada tidak ditimpa. Periksa hasil pembersihan. Migrasi SQLite utama bukan prasyarat rilis Railway.

## Phase 20C — READY FOR PRODUCTION APPROVAL

30 Desember 2026, 06:55 UTC. Persetujuan hanya untuk backup logis dan latihan lokal. Belum ada persetujuan deployment atau pemulihan produksi. Backup di luar repositori: `~/NutriRec-Backups/Phase20C/nutrirec_hybrid_demo-20261230T065526Z-447017.sql.aesgcm`, 41.165 byte, SHA-256 `ba23b0dbfccf781c3c5a0c03d9f575ca82a05140653627e07eeb713efb8ee91a`. Direktori 0700, berkas 0600. Jangan sertakan direktori ini dalam Git, sinkronisasi cloud, build, atau handover. Ini **bukan** snapshot volume Railway.

Target dikonfirmasi lewat engine API dan klien MySQL terpisah. `mysqldump` 9.7.4 melalui SSH memakai `--single-transaction --quick --no-tablespaces --set-gtid-purged=OFF --no-create-db --hex-blob --skip-lock-tables --order-by-primary --skip-dump-date --routines --events --triggers`. Semua tabel InnoDB. Tidak ada routine, event, atau trigger. Dump langsung dienkripsi di memori dengan AES-256-GCM, nonce 12 byte di awal dan tag 16 byte di akhir. Kunci acak berada di Keychain lokal akun macOS pembuat backup. Nama layanan Keychain dan AAD adalah `NutriRec.Phase20C.` diikuti nama berkas tanpa `.sql.aesgcm`. Jangan menghapus item ini. Berkas tanpa akses kunci tidak cukup untuk pemulihan.

Hash DDL dan baris berurutan menurut primary key cocok sebelum dan sesudah dump serta setelah restore MySQL QA 9.7.4: 7/7 tabel, 111 baris (revision 1, kategori 11, gizi 20, relasi 52, makanan 20, prioritas 4, target 3). PK dan FK identik, tiga FK tanpa yatim, 52 pasangan unik. Entrypoint lokal pada hasil restore menaikkan 0006 ke 0008; seluruh nilai aplikasi lama tetap sama. Dry-run 52, apply QA 52, dry-run kedua 52 unchanged, nol update atau kesalahan. Dukungan sumber 20/13/19; 52 status tetap belum diverifikasi. Health, ready, foods dan Hybrid HTTP 200, tiga ID 10/9/7. Tidak ada migrasi atau impor pada produksi.

### Pemulihan dari backup Phase 20C

1. Hentikan penulisan saat insiden, pertahankan DB gagal dan rekonsiliasi perubahan setelah waktu backup. Pastikan persetujuan operator sebelum tindakan terhadap produksi. Dari backend utama, jalankan `.venv/bin/python "$HOME/NutriRec-Backups/Phase20C/verify_restore.py"`. Mode tanpa argumen hanya memeriksa SHA-256, Keychain dan autentikasi ciphertext. Cocokkan juga hash dengan laporan ini.
2. Untuk latihan lokal, buat MySQL baru dari digest Phase 20A dengan `--network none --label nutrirec.restore=phase20c --log-driver=none --tmpfs /var/lib/mysql:rw,nosuid,size=1024m`, skema kosong `nutrirec_hybrid_demo` dan akun QA acak melalui environment proses. Tunggu MySQL siap. Jalankan `.venv/bin/python "$HOME/NutriRec-Backups/Phase20C/verify_restore.py" --restore-empty-local-qa ID_CONTAINER_LENGKAP`. Alat menolak target jaringan, label atau image yang berbeda dan skema tidak kosong. Verifikasi kembali jumlah, hash, relasi dan FK sebelum menggunakan hasilnya. Hapus hanya resource QA tersebut sesudah pengujian.
3. Untuk pemulihan layanan, utamakan perbaikan maju bila data sehat. Bila perlu kembali ke 0006, minta izin terpisah untuk memulihkan ke DB pengganti privat. Gunakan transfer terenkripsi yang disetujui dari hasil pemulihan tervalidasi, bukan restore langsung ke DB aktif. Periksa revisi 0006, integritas, perubahan sejak backup dan aplikasi lama pada DB pengganti sebelum mengalihkan layanan saat pemeliharaan. Pertahankan DB sebelumnya sampai verifikasi pascarilis selesai. Tidak ada pengalihan produksi yang diuji atau dilakukan di sini.

## Riwayat Phase 20B — Railway CLI 5.90.3

30 Desember 2026: `nutrirec-ai` / `production`, API dan MySQL online, deployment sukses masing-masing 22 dan 20 Desember UTC. Health, ready dan OpenAPI HTTP 200. Delapan path dan versi 0.1.0 sama, tetapi `AlergenRingkas` live belum memuat `status_sumber`. Builder Dockerfile, path, mode demo, debug, profil, direktori model, fallback dan versi dataset sesuai. Origin terisi dan panjang token memenuhi syarat; ini bukan uji autentikasi produksi.

Kendala backup Phase 20B telah diselesaikan melalui backup logis Phase 20C. SSH berhasil melalui OpenSSH noninteraktif, menggunakan agen sesi login dan kunci ED25519 yang sudah terdaftar. Penyebab internal timeout pembungkus CLI belum terbukti. Dari root deployment, gunakan konfigurasi sementara berikut bila CLI interaktif macet. Jangan matikan pemeriksaan host. Jalankan setiap perintah pada sesi yang sama.

```sh
umask 077
cfg=$(mktemp)
railway ssh config --dry-run -e production -s nutrirec-ai-hybrid-api --alias nr-hybrid-check > "$cfg"
ssh -F "$cfg" -o BatchMode=yes -o StrictHostKeyChecking=yes -o ForwardAgent=no -o ConnectTimeout=10 -T nr-hybrid-check 'python -' <<'PY'
from app.db.session import engine
with engine.connect() as c:
    c.exec_driver_sql('START TRANSACTION READ ONLY')
    print(c.exec_driver_sql('SELECT DATABASE(), VERSION(), version_num FROM alembic_version').one())
    print(c.exec_driver_sql('SELECT (SELECT COUNT(*) FROM makanan), COUNT(*), COUNT(DISTINCT id_makanan,id_alergen) FROM kandungan_alergen').one())
    c.rollback()
PY
rm -f "$cfg"
```

Koneksi engine API produksi: `nutrirec_hybrid_demo`, MySQL 9.7.4, revisi 0006. Tujuh tabel InnoDB, 20 makanan versi `food-v2-demo-PD11-R2`, 11 kategori, 52 pasangan unik, tanpa duplikasi. FK aktif, tiga pemeriksaan tanpa baris yatim. ID, nama dan versi cocok dengan audit melalui perbandingan hash. Semua status `Belum diverifikasi`, nol kolom audit sumber dari lima yang diharapkan sesudah 0008. Constraint `ck_kandungan_status_valid` tersedia. Database default service bukan penentu koneksi aplikasi. Jangan mengubah variabel. `/ready` 200, `/api/v1/foods` tanpa kunci 401.

QA MySQL 9.7.4 amd64 menggunakan katalog lokal, bukan dump produksi. Fixture dibuat dari seed Excel lalu dikembalikan ke 0006 sebelum metadata diisi. Dump logis dan pemulihan ke skema QA lain menghasilkan tujuh tabel dengan isi identik. Startup dari 0006 terisi menjalankan 0007 dan 0008 tanpa seed ulang. Semua kolom aplikasi lama tetap identik, termasuk catatan alergen. Dry-run 52, apply 52, kedua 0 ditulis dan 52 unchanged. Ini bukan uji pemulihan backup produksi.

### Backup dan pemulihan — hanya sesudah izin terpisah

Workspace aktif Hobby (bukan nilai trial historis pada deployment). Volume Ready, sekitar 170,4 dari 500 MB, di bawah batas manual 50%. API baca Railway mengembalikan nol backup dan nol jadwal. [Dokumentasi Railway](https://docs.railway.com/volumes/backups) tidak menjanjikan jadwal otomatis Hobby. Verifikasi izin operator di Backups. Pilih backup manual pada `nutrirec-ai-hybrid-mysql`, tunggu selesai dan catat ID, waktu, revisi serta deployment terkait. Untuk uji pilih `Restore into new service` dalam project dan environment yang sama. Tinjau biaya, kapasitas, variabel dan perubahan staging sebelum menyetujui deployment salinan privat. Jangan sambungkan aplikasi produksi ke salinan. Periksa ketujuh tabel, jumlah, pasangan, status, FK dan revisi pada salinan.

Alternatif logis sudah diuji pada Phase 20C di atas. Selain latihan migrasi lengkap, mode `--restore-empty-local-qa` berhasil memulihkan 0006 pada container kosong kedua tanpa jaringan. Setelah cleanup, verifikasi SHA-256 dan AES-GCM kembali berhasil. Ekspor baru membutuhkan persetujuan baru.

### Urutan rilis

1. Dari root deployment, cek `railway status` dan `railway deployment list -e production -s nutrirec-ai-hybrid-api --limit 3`. Catat deployment terakhir yang sehat. Pastikan `RAILWAY_DOCKERFILE_PATH=nutrirec-ai-backend/Dockerfile.hybrid`, profil demo run 002, fallback mati, origin yang disetujui dan referensi privat MySQL benar tanpa menampilkan rahasia.
2. Verifikasi backup Phase 20C dan akses Keychain sebelum migrasi. Jika data berubah sejak backup, hentikan rilis dan minta persetujuan backup baru. Pada sesi `railway ssh -e production -s nutrirec-ai-hybrid-api`, dari `/app/nutrirec-ai-backend` periksa target dan revisi dengan perintah berikut. Hentikan jika skema bukan `nutrirec_hybrid_demo` atau revisi berbeda dari 0006 yang diuji.

```sh
python -c 'from app.db.session import engine; c=engine.connect(); print(c.exec_driver_sql("SELECT DATABASE(), version_num FROM alembic_version").all()); c.close()'
python -m alembic current
python -c 'from app.db.session import engine; c=engine.connect(); print(c.exec_driver_sql("SELECT (SELECT COUNT(*) FROM makanan), COUNT(*), COUNT(DISTINCT id_makanan,id_alergen) FROM kandungan_alergen").one()); c.close()'
```

Harus 20 makanan dan 52 pasangan unik untuk jalur audit penuh. Jangan lanjutkan bila hitungan berbeda atau revisi belum didukung. Untuk katalog terisi, uji terlebih dahulu pada salinan staging yang disetujui; startup tidak menambahkan relasi pada katalog yang telah berisi makanan.

3. Hanya setelah izin produksi, keluar dari SSH dan jalankan `railway up --service nutrirec-ai-hybrid-api --environment production` dari root deployment. Startup menjalankan `alembic upgrade head`, mengisi Excel hanya bila tabel makanan kosong, lalu memeriksa model. Tidak ada reset atau impor audit otomatis.
4. Masuk lagi lewat SSH, ulangi pemeriksaan skema dan pastikan 0008. Jalankan `python scripts/import_source_audit.py --dry-run`. Harus 52 pasangan DB dan audit, 20/13/19, nol kesalahan. Jika DB hanya 42, hentikan apply produksi dan rekonsiliasi sepuluh pasangan tanpa menghapus atau membuat bukti otomatis. Setelah persetujuan terpisah, jalankan `python scripts/import_source_audit.py --apply`, lalu ulangi dry-run: 52 unchanged. Jangan gunakan `railway run` lokal untuk operasi ini.
5. Periksa `/health`, `/ready`, `/openapi.json` pada `https://nutrirec-ai-hybrid-api-production.up.railway.app`, skema sumber, 401, 52 metadata melalui foods, koleksi 22 skenario, lima ranking dan E2E Laravel. Jangan ekspor environment berisi kunci.
6. Jika gagal, hentikan penulisan dan impor. Melalui Deployments Railway pilih deployment sehat sebelumnya dan Rollback bila kompatibel dengan skema. Redeploy versi terbaru bukan rollback. Jika data rusak, simpan salinan keadaan gagal, pulihkan backup ke volume terpisah, validasi revisi, jumlah dan bukti sebelum mengalihkan koneksi dengan persetujuan. Jangan memaksa downgrade 0008 berisi metadata. Ulangi pemeriksaan kesehatan dan kontrak versi yang dipulihkan.

Deployment sehat teramati `954c7a01-7bbd-40f2-b86f-de6dbfbb7a09` (22 Desember UTC, SUCCESS, `canRollback=true` saat Phase 20C). Periksa kembali ID dan `canRollback` sesudah rilis. Perintah kedua di bawah adalah mutasi, **hanya** untuk insiden dengan persetujuan dan target database kompatibel. Pemeriksaan langsung menunjukkan head Alembic lama 0006 dan startup menjalankan upgrade head. Jangan rollback aplikasi lama langsung pada DB 0008. Gunakan perbaikan maju atau pemulihan terkoordinasi ke 0006 sesuai prosedur Phase 20C.

```sh
railway api 'query { deployment(id:"954c7a01-7bbd-40f2-b86f-de6dbfbb7a09"){status canRollback} }'
```

```sh
railway api 'mutation { deploymentRollback(id:"954c7a01-7bbd-40f2-b86f-de6dbfbb7a09") }'
```

## Git — arsip seleksi manual Phase 21–22

> Daftar historis, bukan instruksi staging untuk rekonsiliasi dari `9b4d381`. Jangan jalankan blok berikut pada worktree rekonsiliasi. Pertahankan Dockerfile dan dependency upstream. Katalog, lembar audit, model, dan screenshot tidak termasuk dalam seleksi rekonsiliasi.

Periksa diff setiap kelompok sebelum staging dan `git diff --cached` sebelum commit. Perintah berikut untuk Bash, bukan tindakan yang sudah dijalankan. Folder deployment saudara tidak termasuk repositori. Tinjau izin katalog dan dokumen audit sebelum menyertakannya.

```bash
# A — feat: sinkronkan metadata sumber dan kelayakan rekomendasi Hybrid
git add -- laravel/app/Http/Controllers/AiApiController.php laravel/resources/js/app.js laravel/resources/views/{daftaralergi,layouts/app}.blade.php
git add -- nutrirec-ai-backend/alembic/{env.py,versions/0007_pengelola_status_alergen.py,versions/0008_source_audit_metadata.py} nutrirec-ai-backend/app/{api/v1/{food_statistics,foods,hybrid,rekomendasi},core/allergen_review,main,models/alergen,repositories/makanan_repo,schemas/makanan,services/{hybrid_service,makanan_service}}.py
git add -- nutrirec-ai-backend/config/phase7/model_integration.json nutrirec-ai-backend/scripts/{catalog_paths,demo_content_based,demo_interaktif,demo_ml_exploratory,import_allergen_reviews,import_dataset,import_source_audit,phase3_feature_preprocessing,prepare_ml_features,prepare_survey,sync_allergen_verification}.py
# Hanya jika distribusi diizinkan:
git add -- data/{DatasetMakanan.csv,Dataset_makanan.xlsx,Dataset_makanan.sha256} nutrirec-ai-backend/docs/NutriRec_Audit_52.csv
# B — test: uji audit, filter, inferensi dan container MySQL
git add -- laravel/tests/integration.test.js nutrirec-ai-backend/scripts/{qa_hybrid_docker,test_hybrid_scenarios}.py nutrirec-ai-backend/tests/{conftest,test_allergen_catalog,test_allergen_owner_migration,test_allergen_verification_sync,test_demo_ml_exploratory,test_demo_mode,test_hybrid_recommendations,test_import_allergen_reviews,test_import_dataset_csv,test_import_dataset_relations,test_recommendations,test_source_audit_import}.py
# A dan C — tambahan Phase 21, setelah meninjau diff dan gambar
 git add -- .gitignore laravel/resources/css/style.css
 git add -- nutrirec-ai-backend/docs/api-handover/LIVE_API_TEST_REPORT.md Laporan/Phase21/{375-{alergi,beranda,hasil,info,kalori,kosong,pilih,prioritas},390-{alergi,hasil},430-hasil,768-hasil,1366-{hasil,kosong,pilih}}.png
# C — docs: perbarui kontrak API dan prosedur rilis Phase 21
git add -- nutrirec-ai-backend/README.md nutrirec-ai-backend/docs/{ALLERGEN_OWNER_REVIEW_GUIDE,ALLERGEN_SOURCE_VALIDATION_REPORT,DATASET_RECONCILIATION_REPORT,DEPLOYMENT_READINESS_REPORT,END_TO_END_VALIDATION_REPORT,FINAL_SYSTEM_VALIDATION_REPORT,HYBRID_INFERENCE_VALIDATION,RECOMMENDATION_DIAGNOSIS}.md
git add -- nutrirec-ai-backend/docs/api-handover/{README,API_ENDPOINT_REFERENCE,API_INTEGRATION_GUIDE,AUTHENTICATION_GUIDE,ARCHITECTURE,DATASET_INFORMATION,END_TO_END_TEST_REPORT,ERROR_CODES,Laravel_Integration_Example,LOCAL_VALIDATION_REPORT,MODEL_CARD}.md nutrirec-ai-backend/docs/api-handover/{openapi,NutriRec_AI_API.postman_collection,NutriRec_AI_Hybrid.postman_environment}.json
```

- D — katalog, checksum dan audit CSV hanya jika izin distribusi dikonfirmasi. Jangan menganggap izin deployment sebagai izin publikasi dataset atau model.
- E — kecualikan `.env`, environment lokal Postman, DB, dump, arsip privat, survei mentah, model privat, catatan keputusan pengelola dan notebook yang belum ditinjau.
- F — abaikan cache, log, output build, salinan skrip cadangan dan checkout preview terpisah. Jangan hapus berkas pengguna.
- G — pertahankan perubahan `laravel/CLAUDE.md`, gambar distribusi rating, konfigurasi eksperimen, skrip dan tes riset, laporan historis, Dockerfile lokal dan penghapusan `data/Dataset_makanan_fix.xlsx` serta `nutrirec-ai-backend/data/Dataset_makanan_revisi.xlsx`. Tinjau terpisah. Dockerfile lokal bukan salinan identik runtime Railway.

Untuk Phase 22, pilih hanya kelompok yang disetujui. Periksa `git diff --cached --check` dan `git diff --cached --stat`. Usulan pesan untuk perubahan penerimaan: `fix(ui): prevent overlapping allergy touch targets and document Phase 21 acceptance`. Pisahkan commit fitur dan pengujian sebelumnya sesuai kelompok A/B. Belum ada staging atau commit.
