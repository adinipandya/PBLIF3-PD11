# Contoh Laravel di sisi server

Contoh berikut memakai rute dan validasi `AiApiController` yang sudah ada. Panggil dari pengendali atau layanan Laravel, bukan dari JavaScript. `$validated` berisi empat kolom [permintaan](API_ENDPOINT_REFERENCE.md) yang telah diperiksa, termasuk konsistensi `status_alergi` dan `alergen_ids`.

```php
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Support\Facades\Http;

// Di dalam AiApiController, setelah validasi masukan.
$url = rtrim((string) config('services.nutrirec_ai.base_url'), '/');
$key = config('services.nutrirec_ai.access_token');
if ($url === '' || blank($key)) {
    return response()->json(['message' => 'Layanan belum dikonfigurasi.'], 503);
}

try {
    $response = Http::acceptJson()
        ->withHeader('X-API-Key', $key)
        ->connectTimeout((int) config('services.nutrirec_ai.connect_timeout', 5))
        ->timeout((int) config('services.nutrirec_ai.timeout', 30))
        ->post($url . '/api/v1/recommendations/hybrid', $validated);
} catch (ConnectionException) {
    return response()->json(['message' => 'Layanan tidak dapat dihubungi.'], 503);
}

if (! $response->successful()) {
    $status = match (true) {
        $response->status() === 422 => 422,
        $response->status() === 401, $response->serverError() => 503,
        default => 502,
    };
    return response()->json(['message' => 'Permintaan tidak dapat diproses.'], $status);
}

$data = $response->json();
if (! $this->isValidRecommendationResponse($data)) {
    return response()->json(['message' => 'Respons rekomendasi tidak valid.'], 502);
}
return response()->json($data);
```

Gunakan `GET /ai/reference-data` untuk mengisi pilihan sebelum mengirim formulir ke `POST /ai/recommendations/hybrid`. Untuk uji sintetis tanpa alergi gunakan target 2, prioritas 1, `false`, `[]` setelah memeriksa referensi. Jangan kirim token ke Blade atau peramban.

Pertahankan posisi `kandidat` sebagai peringkat dan tampilkan `peringatan`. Jika daftar kosong, tampilkan `pesan_kosong`. Jika `metode_digunakan="content_based_fallback"`, tampilkan skor CBF dengan label cadangan, bukan ML. Pada Hybrid penuh tampilkan `skor_hybrid` dari API, tanpa menghitung ulang.
