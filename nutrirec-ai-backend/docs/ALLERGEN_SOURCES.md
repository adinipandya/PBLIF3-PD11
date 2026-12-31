## Dataset akademik sekunder dan audit daring

Katalog NutriRec AI menggunakan data sekunder yang ditelusuri dari halaman makanan NutriNusa untuk penelitian dan demonstrasi akademik. `NutriRec_Audit_52.csv` mencatat 52 pasangan: 20 didukung tag eksplisit, 13 nama/uraian, 19 belum pasti. Tingkat dukungan ini hanya menyatakan apa yang tercatat pada halaman saat ditelaah; bukan resep penyedia, bukti bahwa bahan dipakai pada varian/porsi tertentu, jaminan tidak ada alergen, ataupun validasi klinis. Audit mencatat URL dan tanggal telaah 2026-12-29; cakupan mencakup telaah daring saja.

Dataset operasional CSV memuat 42 relasi; workbook memuat 52. Sepuluh pasangan workbook saja tetap dipertahankan sebagai konflik terbuka. Import audit sumber menyimpan status dukungan terpisah dari status persetujuan ahli dan tidak mengubah relasi, nutrisi, model, alpha, atau keputusan filter.

## F. Sumber resmi: deklarasi bahan dan kontak silang alergen

Kedua PDF diterbitkan oleh **Codex Alimentarius Commission (FAO/WHO)** dan diakses **28 Desember 2026 (WIB)**. Tahun perubahan terakhir pada [indeks Codex](https://codex.fao.org/codex-texts/find-a-codex-text) sesuai dengan riwayat di masing-masing PDF. Keduanya merupakan acuan internasional, bukan penetapan kewajiban hukum Indonesia. Halaman label BPOM yang dicoba mengembalikan HTTP 404; ketentuan BPOM terkini belum terverifikasi di sini.

### F.1. Deklarasi pada label pangan prapaket

[General Standard for the Labelling of Pre-packaged Foods — CXS 1-1985](https://codex.fao.org/restapi/searchstandard/CXS_001e.pdf?lang=en&id=31). **Status:** standar diadopsi 1985, direvisi 2024 terkait alergen, diamendemen 2026 termasuk penambahan lampiran pelabelan kehati-hatian.

- **Dukungan:** §4.2.1.4 menetapkan deklarasi dengan nama spesifik untuk bahan yang sengaja digunakan: serealia mengandung gluten (gandum, rye, barley dan kerabat yang ditentukan), krustasea, telur, ikan, kacang tanah, susu, wijen, serta kacang pohon tertentu (almond, mete, hazelnut, pecan, pistachio, walnut), termasuk produk turunannya. §4.2.1.5 memuat kelompok tambahan, termasuk kedelai, yang dapat diwajibkan berdasarkan penilaian risiko populasi dan pertimbangan pengelolaan risiko. §4.2.1.6 mengatur kemungkinan pengecualian bahan turunan oleh otoritas berdasarkan penilaian risiko.
- **Batasan:** lampiran §§4–5 membedakan peringatan seperti *may contain* (mungkin mengandung) dari deklarasi bahan. Penggunaannya mempertimbangkan risiko sisa setelah pengendalian dan ambang tindakan. Peringatan bukan bukti bahan sengaja ditambahkan; ketiadaannya bukan jaminan bebas alergen. Standar ini tidak memverifikasi resep atau hidangan tertentu.

### F.2. Kontak silang alergen dalam pengolahan pangan

[Code of Practice on Food Allergen Management for Food Business Operators — CXC 80-2020](https://codex.fao.org/restapi/searchstandard/CXC_080e.pdf?lang=en&id=7627). **Status:** pedoman praktik diadopsi 2020, diamendemen 2026 untuk menyelaraskan pendahuluan, cakupan dan definisi dengan revisi CXS 1 tahun 2024.

- **Dukungan:** §2.3 mendefinisikan kontak silang (*allergen cross-contact*) sebagai masuknya pangan atau bahan alergen secara tidak sengaja ke pangan lain yang tidak dimaksudkan mengandungnya. §§4 dan 6 membahas pemisahan area, penataan peralatan dan pembersihan untuk mencegah atau mengurangi perpindahan tersebut.
- **Batasan:** pedoman pengendalian bukan bukti praktik dapur tertentu. Nama menu dan daftar bahan saja tidak dapat memastikan ada atau tidaknya kontak silang. Bila informasi proses tidak tersedia, status kontak silang tetap **belum diketahui**.

## H. Klasifikasi kategori alergen NutriRec

Pemetaan berikut membandingkan 11 kategori internal (`scripts/build_survey_candidate.py`, `ALLERGEN_CANONICAL`) dengan F.1. Pemetaan ini bukan diagnosis atau validasi keamanan menu.

| ID dan kategori NutriRec | Klasifikasi terhadap Codex | Batas pemetaan |
|---|---|---|
| 1 Telur; 10 Ikan | Padanan langsung, §4.2.1.4 | Ikan terpisah dari krustasea. |
| 7 Gandum | Nama spesifik dalam kelompok serealia, §4.2.1.4 | Bukan sinonim semua sumber gluten; tidak otomatis mencakup rye atau barley. |
| 2 Kedelai | Deklarasi tambahan bersyarat, §4.2.1.5 | Bukan bagian dari daftar utama §4.2.1.4; tetap kategori tersendiri di NutriRec. |
| 8 Kacang-kacangan | Kelompok gabungan internal, padanan parsial | Codex membedakan kacang tanah dan jenis kacang pohon tertentu. Nama umum tidak memastikan jenis atau cakupan kedelai. |
| 9 Udang/seafood | Kelompok gabungan internal, padanan parsial | Udang termasuk krustasea. Istilah *seafood* tidak memastikan cakupan ikan atau moluska. |
| 3 Jagung; 4 Kelapa; 5 Ayam; 6 Daging sapi; 11 Beras | Kategori khusus NutriRec | Tidak disebut tersendiri dalam daftar §§4.2.1.4–5. Bukan berarti tidak dapat memicu alergi. Kelapa tidak termasuk enam kacang pohon pada §4.2.1.4. |

**Celah cakupan:** susu dan wijen, misalnya, tercantum di §4.2.1.4 tetapi tidak memiliki ID tersendiri dalam 11 kategori ini. Tidak ada kecocokan pada filter NutriRec bukan bukti bebas alergen atau bebas kontak silang.
