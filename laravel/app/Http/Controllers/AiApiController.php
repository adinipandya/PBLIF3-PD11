<?php

namespace App\Http\Controllers;

use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;

class AiApiController extends Controller
{
    public function referenceData()
    {
        return $this->forward('GET', '/api/v1/reference-data');
    }

    public function recommendations(Request $request)
    {
        $validated = $request->validate([
            'target_kalori_id' => ['required', 'integer', 'min:1'],
            'prioritas_id' => ['required', 'integer', 'min:1'],
            'status_alergi' => ['required', 'boolean'],
            'alergen_ids' => ['present', 'array'],
            'alergen_ids.*' => ['integer', 'min:1', 'distinct'],
        ]);

        if (($validated['status_alergi'] && count($validated['alergen_ids']) === 0)
            || (! $validated['status_alergi'] && count($validated['alergen_ids']) > 0)) {
            return response()->json(['message' => 'Pilihan alergi tidak konsisten.'], 422);
        }

        $response = $this->forward('POST', '/api/v1/recommendations/hybrid', $validated);
        if ($response->getStatusCode() < 200 || $response->getStatusCode() >= 300) {
            return $response;
        }

        $data = $response->getData(true);
        if (! $this->isValidRecommendationResponse($data)) {
            Log::warning('AI API returned an invalid recommendation response.');
            return response()->json(['message' => 'Respons rekomendasi tidak valid. Coba lagi nanti.'], 502);
        }

        return $response;
    }

    private function forward(string $method, string $path, ?array $payload = null)
    {
        $baseUrl = rtrim((string) config('services.nutrirec_ai.base_url'), '/');
        $token = (string) config('services.nutrirec_ai.access_token');
        if ($baseUrl === '' || $token === '') {
            return response()->json(['message' => 'Layanan rekomendasi belum dikonfigurasi.'], 503);
        }

        try {
            $request = Http::acceptJson()
                ->withoutRedirecting()
                ->withHeader('X-API-Key', $token)
                ->connectTimeout((int) config('services.nutrirec_ai.connect_timeout', 5))
                ->timeout((int) config('services.nutrirec_ai.timeout', 30));
            $upstream = $method === 'GET'
                ? $request->get($baseUrl.$path)
                : $request->post($baseUrl.$path, $payload ?? []);
        } catch (ConnectionException) {
            return response()->json(['message' => 'Layanan rekomendasi tidak dapat dihubungi. Coba lagi nanti.'], 503);
        }

        if ($upstream->status() === 401) {
            Log::error('AI API rejected Laravel service credentials.');
            return response()->json(['message' => 'Layanan rekomendasi belum dapat memverifikasi akses.'], 503);
        }
        if ($upstream->status() === 422) {
            return response()->json(['message' => 'Pilihan personalisasi tidak valid. Periksa kembali pilihan Anda.'], 422);
        }
        if ($upstream->serverError() || $upstream->status() === 503) {
            return response()->json(['message' => 'Layanan rekomendasi sementara tidak tersedia.'], 503);
        }
        if (! $upstream->successful()) {
            return response()->json(['message' => 'Layanan rekomendasi gagal memproses permintaan.'], 502);
        }

        return response()->json($upstream->json(), $upstream->status());
    }

    private function isValidRecommendationResponse(mixed $data): bool
    {
        if (! is_array($data)
            || ! is_string($data['versi_model'] ?? null)
            || ! is_string($data['versi_dataset'] ?? null)
            || ! is_string($data['peringatan'] ?? null)
            || ! is_bool($data['fallback_digunakan'] ?? null)
            || ! $this->isFiniteNumber($data['alpha'] ?? null)
            || $data['alpha'] < 0 || $data['alpha'] > 1
            || ! is_int($data['jumlah_kandidat'] ?? null)
            || ! is_array($data['kandidat'] ?? null)
            || count($data['kandidat']) > 3
            || $data['jumlah_kandidat'] !== count($data['kandidat'])) {
            return false;
        }

        $method = $data['metode_digunakan'] ?? null;
        if ($method === 'hybrid') {
            if ($data['fallback_digunakan'] !== false) {
                return false;
            }
        } elseif ($method !== 'content_based_fallback' || $data['fallback_digunakan'] !== true) {
            return false;
        }

        foreach ($data['kandidat'] as $candidate) {
            if (! is_array($candidate)
                || ! is_int($candidate['id_makanan'] ?? null)
                || ! is_string($candidate['nama_makanan'] ?? null)
                || ! is_string($candidate['deskripsi_porsi'] ?? null)) {
                return false;
            }

            // FastAPI's Decimal schema is documented as a JSON string; score
            // fields are OpenAPI numbers and are therefore kept strictly numeric.
            foreach (['kalori', 'protein', 'karbohidrat', 'lemak'] as $field) {
                if (! $this->isFiniteDecimalValue($candidate[$field] ?? null)) {
                    return false;
                }
            }
            if (! $this->isFiniteNumber($candidate['skor_content_based'] ?? null)
                || ! $this->isFiniteNumber($candidate['skor_hybrid'] ?? null)
                || (float) $candidate['skor_content_based'] < 0 || (float) $candidate['skor_content_based'] > 100
                || (float) $candidate['skor_hybrid'] < 0 || (float) $candidate['skor_hybrid'] > 100) {
                return false;
            }

            if (! array_key_exists('skor_ml', $candidate)) {
                return false;
            }
            $mlScore = $candidate['skor_ml'];
            if ($method === 'hybrid' && (! $this->isFiniteNumber($mlScore)
                || $mlScore < 0 || $mlScore > 100)) {
                return false;
            }
            if ($method === 'content_based_fallback' && $mlScore !== null) {
                return false;
            }
        }

        return true;
    }

    private function isFiniteNumber(mixed $value): bool
    {
        return (is_int($value) || is_float($value)) && is_finite((float) $value);
    }

    private function isFiniteDecimalValue(mixed $value): bool
    {
        if (is_int($value) || is_float($value)) {
            return is_finite((float) $value);
        }

        return is_string($value) && trim($value) !== '' && is_numeric($value) && is_finite((float) $value);
    }
}
