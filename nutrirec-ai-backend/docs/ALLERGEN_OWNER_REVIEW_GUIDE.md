# Impor hasil pemeriksaan alergen pengelola

Importer menerima CSV atau XLSX dengan sheet `Verifikasi Alergen` dan header persis seperti `ALLERGEN_OWNER_REVIEW_TEMPLATE.csv`. Satu baris untuk satu relasi yang sudah ada di database. ID makanan, alergen, dan versi wajib cocok. Pasangan tidak ditambah/dihapus oleh importer.

## Dry-run lokal

```sh
cd nutrirec-ai-backend
DATABASE_URL='sqlite:///nutrirec-dev.db' .venv/bin/python scripts/import_allergen_reviews.py --file docs/ALLERGEN_OWNER_REVIEW_TEMPLATE.csv
```

Dry-run adalah default. Isi hanya data yang benar-benar dicatat. `review_scope=pengelola` hanya menerima `Diperiksa pengelola` atau `Perlu pemeriksaan lanjutan`; tidak mengesahkan keamanan alergi. `review_scope=ahli` dan `status=Terverifikasi` memerlukan metadata ahli, bukti persetujuan, seluruh 11 kategori ditinjau, konflik selesai, serta status kontak silang terkendali. Importer memvalidasi kelengkapan, bukan mengautentikasi identitas reviewer atau mengesahkan URL.

Setelah dry-run ditinjau dan DB lokal sudah dimigrasikan:

```sh
DATABASE_URL='sqlite:///nutrirec-dev.db' .venv/bin/python scripts/import_allergen_reviews.py --file /path/to/review.csv --apply
```

Uji dahulu di DB test terisolasi:

```sh
DATABASE_URL='sqlite:////tmp/nutrirec-review-test.db' .venv/bin/python -m alembic upgrade head
DATABASE_URL='sqlite:////tmp/nutrirec-review-test.db' .venv/bin/python scripts/import_dataset.py --file ../data/DatasetMakanan.csv
DATABASE_URL='sqlite:////tmp/nutrirec-review-test.db' .venv/bin/python scripts/import_allergen_reviews.py --file /path/to/review.csv
```

Untuk Railway, tidak ada perintah tulis production yang dijalankan. Operator harus menyiapkan backup, menguji migrasi pada clone, mengonfirmasi target service/database, lalu menjalankan migrasi dan import secara sadar dari console privat. Jangan menaruh URL DB, token, atau kredensial di command history. Deployment tetap manual; `railway up` tidak dijalankan.

## Import audit sumber akademik

Audit daring 52 baris terpisah dari lembar review pengelola/ahli. Importer mengisi lima field sumber akademik tanpa mengubah status verifikasi alergen.

```sh
cd nutrirec-ai-backend
DATABASE_URL='sqlite:///nutrirec-dev.db' .venv/bin/python scripts/import_source_audit.py --dry-run
DATABASE_URL='sqlite:///nutrirec-dev.db' .venv/bin/python scripts/import_source_audit.py --apply
```

Dry-run wajib ditinjau dahulu. Import harus dijalankan pada clone/test sebelum database yang dipakai aplikasi. Import sumber daring tidak membuktikan komposisi aktual, tidak menyatakan alergen tidak ada, dan tidak menjadi verifikasi ahli. Versi atau pasangan yang tidak cocok membatalkan transaksi, kecuali selisih tepat sepuluh pasangan khusus Excel yang dilaporkan terpisah pada katalog CSV 42 relasi. Importer tidak menambah pasangan tersebut.

`categories_reviewed` tidak menyatakan bahan absen. Untuk pilihan alergi, setiap relasi harus mendukung `categories_absent` secara eksplisit, tanpa benturan dengan alergen tercatat, konflik terbuka atau indikasi tambahan. Wajib `conflict_resolved=true`, `cross_contact_reviewed=true` dan `cross_contact_status=Risiko terkendali`. Jangan mengisi nilai tersebut tanpa bukti. Status `Perlu pemeriksaan lanjutan` tetap terpisah.

## Status hasil

API `foods` memaparkan `Diperiksa pengelola` secara eksplisit. Status itu tidak diperlakukan sebagai persetujuan ahli. Rekomendasi untuk pengguna dengan alergi tetap memerlukan bukti cakupan kategori yang lengkap; relasi kosong dan kategori belum ditinjau tetap diblokir. Import katalog menambah pasangan baru saja dan tidak mengganti bukti pasangan lama. Perubahan versi dataset menolak impor review sehingga perlu diperiksa ulang.
