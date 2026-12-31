# Integrasi Laravel Server-Side — NutriRec AI

> Catatan versi: contoh kode awal di bawah bersifat historis dan tidak cocok sebagai salinan implementasi aktif. Untuk route, key environment, validasi dan timeout yang dipakai aplikasi saat ini, ikuti [UI_TEAM_HANDOFF.md](docs/api-handover/UI_TEAM_HANDOFF.md) dan [API_INTEGRATION_GUIDE.md](API_INTEGRATION_GUIDE.md). Proxy aktif hanya `GET /ai/reference-data` dan `POST /ai/recommendations/hybrid`; gunakan `NUTRIREC_AI_API_URL`, `NUTRIREC_AI_API_ACCESS_TOKEN`, `NUTRIREC_AI_CONNECT_TIMEOUT` dan `NUTRIREC_AI_TIMEOUT`. Jangan gunakan route foods/CBF contoh di bawah seolah tersedia.

## Konfigurasi Laravel

Tambahkan ke `.env` Laravel lokal (jangan commit nilai token):

```dotenv
NUTRIREC_API_BASE_URL=http://127.0.0.1:8799
NUTRIREC_API_KEY=YOUR_API_KEY
```

Deklarasikan di `config/services.php`:

```php
'nutrirec' => [
    'base_url' => env('NUTRIREC_API_BASE_URL', 'http://127.0.0.1:8799'),
    'api_key' => env('NUTRIREC_API_KEY'),
],
```

Gunakan Laravel HTTP Client hanya dari controller/service Laravel. Jangan
letakkan key di Blade, HTML, JavaScript browser, Vite `VITE_*`, atau response
halaman.

## Contoh pemanggilan

```php
use Illuminate\Support\Facades\Http;

$api = rtrim(config('services.nutrirec.base_url'), '/');
$key = config('services.nutrirec.api_key');
$client = Http::acceptJson()->withHeaders(['X-API-Key' => $key])->timeout(8);

$references = $client->get("{$api}/api/v1/reference-data");
$foods = $client->get("{$api}/api/v1/foods");
$food = $client->get("{$api}/api/v1/foods/10");
$recommendations = $client->post("{$api}/api/v1/recommendations/hybrid", [
    'target_kalori_id' => 2,
    'prioritas_id' => 1,
    'status_alergi' => false,
    'alergen_ids' => [],
]);
```

Gunakan ID target/prioritas/alergen dari `reference-data`, bukan label atau ID
hardcoded. Daftar makanan menggunakan `$foods->json('items', [])`; kandidat
hybrid menggunakan `$recommendations->json('kandidat', [])`. Pemetaan komponen UI
yang disarankan: nama/porsi/nutrisi untuk kartu menu, `skor_hybrid` sebagai
skor kesesuaian, `peringatan` sebagai notifikasi yang tetap terlihat, dan
`pesan_kosong` untuk state kosong. Jangan menyebut skor sebagai akurasi,
probabilitas, atau bukti keamanan alergi.

## Error, fallback, dan timeout

```php
if ($references->unauthorized() || $recommendations->unauthorized()) {
    // Periksa konfigurasi secret server-side; jangan kirim secret ke browser.
}
if ($recommendations->unprocessableEntity() || $recommendations->badRequest()) {
    // Tampilkan kesalahan input generik dan validasi ulang pilihan reference data.
}
if ($recommendations->serverError() || $recommendations->failed()) {
    // Tangani 503 model/DB dan 5xx tanpa menampilkan stack trace.
}
$result = $recommendations->json();
if (($result['fallback_digunakan'] ?? false) === true) {
    // skor_ml bisa null; gunakan skor_hybrid/CBF dan beri label fallback.
}
```

Laravel HTTP Client melempar timeout/connect exception, sehingga bungkus call
dengan `try/catch (\Illuminate\Http\Client\ConnectionException $e)` dan tampilkan
state layanan sementara tidak tersedia. Batasi timeout serta jangan otomatis
mengulang POST tanpa kebutuhan. Bila `jumlah_kandidat=0`, tampilkan empty state,
bukan error transport. Bila hasil kurang dari tiga, render jumlah aktual.

## Origin/CORS dan demo

Server-side Laravel-to-FastAPI tidak membutuhkan CORS browser. Jika browser
memanggil API langsung, key akan terekspos; pola tersebut tidak didukung.
Origin perlu diizinkan hanya bila ada alur browser yang disepakati, tetapi
allowlist CORS bukan autentikasi.

API/demo terakhir diperiksa di `http://127.0.0.1:8799`; proses dapat berhenti.
Phase 9 memeriksa port dan saat pemeriksaan API demo tidak aktif. Jangan
menganggap contoh URL tersebut permanen atau online. Model run 002 hanya demo
lokal, katalog alergen belum terverifikasi, dan izin model turunan survei belum
terkonfirmasi untuk distribusi eksternal.
