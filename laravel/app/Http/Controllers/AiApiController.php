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
        if (! is_array($data) || ! isset($data['kandidat']) || ! is_array($data['kandidat'])) {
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
}
