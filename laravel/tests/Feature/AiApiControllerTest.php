<?php

namespace Tests\Feature;

use Illuminate\Support\Facades\Http;
use Illuminate\Http\Client\ConnectionException;
use Tests\TestCase;

class AiApiControllerTest extends TestCase
{
    protected function setUp(): void
    {
        parent::setUp();
        config([
            'services.nutrirec_ai.base_url' => 'https://ai.example.test',
            'services.nutrirec_ai.access_token' => 'test-token-not-a-production-secret',
        ]);
    }

    public function test_reference_data_is_proxied_with_server_side_api_key(): void
    {
        Http::fake(['ai.example.test/*' => Http::response([
            'target_kalori' => [['id_target' => 1, 'nama_kategori' => 'Sedang']],
            'prioritas_nutrisi' => [['id_prioritas' => 2, 'nama_prioritas' => 'Protein', 'jenis' => 'protein']],
            'alergen' => [],
        ])]);

        $this->getJson('/ai/reference-data')->assertOk()->assertJsonPath('target_kalori.0.id_target', 1);

        Http::assertSent(fn ($request) => $request->hasHeader('X-API-Key', 'test-token-not-a-production-secret')
            && str_ends_with($request->url(), '/api/v1/reference-data'));
    }

    public function test_hybrid_recommendations_are_validated_and_proxied(): void
    {
        Http::fake(['ai.example.test/*' => Http::response([
            'versi_model' => 'CBF-only', 'versi_dataset' => 'demo-test', 'metode_digunakan' => 'content_based_fallback',
            'fallback_digunakan' => true, 'alpha' => 0.5, 'jumlah_kandidat' => 0, 'kandidat' => [],
            'peringatan' => 'Demonstration catalog.',
        ])]);

        $payload = ['target_kalori_id' => 1, 'prioritas_id' => 2, 'status_alergi' => true, 'alergen_ids' => [3]];
        $this->postJson('/ai/recommendations/hybrid', $payload)
            ->assertOk()->assertJsonPath('versi_model', 'CBF-only')->assertJsonPath('fallback_digunakan', true);

        Http::assertSent(fn ($request) => $request->hasHeader('X-API-Key')
            && $request->data() === $payload);
    }

    public function test_full_hybrid_response_with_real_score_fields_is_proxied(): void
    {
        $candidate = [
            'id_makanan' => 10, 'nama_makanan' => 'Synthetic meal', 'deskripsi_porsi' => 'Synthetic portion',
            'berat_porsi_gram' => '100', 'kalori' => '300', 'protein' => '20', 'karbohidrat' => '30', 'lemak' => '10',
            'skor_content_based' => 80.0, 'skor_ml' => 70.0, 'skor_hybrid' => 75.0,
        ];
        Http::fake(['ai.example.test/*' => Http::response([
            'mode' => 'hybrid_eksploratif', 'versi_model' => 'Random Forest:run-002', 'versi_dataset' => 'demo-test',
            'metode_digunakan' => 'hybrid', 'fallback_digunakan' => false, 'alpha' => 0.5,
            'jumlah_kandidat' => 1, 'kandidat' => [$candidate], 'pesan_kosong' => null, 'peringatan' => 'Academic demo.',
        ])]);

        $this->postJson('/ai/recommendations/hybrid', [
            'target_kalori_id' => 2, 'prioritas_id' => 1, 'status_alergi' => false, 'alergen_ids' => [],
        ])->assertOk()
            ->assertJsonPath('metode_digunakan', 'hybrid')
            ->assertJsonPath('fallback_digunakan', false)
            ->assertJsonPath('kandidat.0.skor_hybrid', 75);
    }

    public function test_malformed_hybrid_response_is_rejected_with_safe_502(): void
    {
        Http::fake(['ai.example.test/*' => Http::response([
            'metode_digunakan' => 'hybrid', 'fallback_digunakan' => false,
            'jumlah_kandidat' => 1, 'kandidat' => [['id_makanan' => 10, 'skor_hybrid' => 'not-a-score']],
        ])]);

        $this->postJson('/ai/recommendations/hybrid', [
            'target_kalori_id' => 2, 'prioritas_id' => 1, 'status_alergi' => false, 'alergen_ids' => [],
        ])->assertStatus(502)
            ->assertExactJson(['message' => 'Respons rekomendasi tidak valid. Coba lagi nanti.']);
    }

    public function test_empty_hybrid_candidate_list_is_valid_and_preserved(): void
    {
        Http::fake(['ai.example.test/*' => Http::response([
            'mode' => 'hybrid_eksploratif', 'versi_model' => 'Random Forest:run-002', 'versi_dataset' => 'demo-test',
            'metode_digunakan' => 'hybrid', 'fallback_digunakan' => false, 'alpha' => 0.5,
            'jumlah_kandidat' => 0, 'kandidat' => [], 'pesan_kosong' => 'No eligible candidates.', 'peringatan' => 'Academic demo.',
        ])]);

        $this->postJson('/ai/recommendations/hybrid', [
            'target_kalori_id' => 2, 'prioritas_id' => 1, 'status_alergi' => false, 'alergen_ids' => [],
        ])->assertOk()->assertJsonPath('jumlah_kandidat', 0)->assertJsonPath('kandidat', []);
    }

    public function test_upstream_auth_failure_is_sanitized(): void
    {
        Http::fake(['ai.example.test/*' => Http::response(['detail' => 'private upstream detail'], 401)]);
        $this->getJson('/ai/reference-data')->assertStatus(503)
            ->assertExactJson(['message' => 'Layanan rekomendasi belum dapat memverifikasi akses.']);
    }

    public function test_upstream_connection_timeout_is_returned_as_safe_503(): void
    {
        Http::fake(function () {
            throw new ConnectionException('synthetic transport failure');
        });

        $this->getJson('/ai/reference-data')->assertStatus(503)
            ->assertExactJson(['message' => 'Layanan rekomendasi tidak dapat dihubungi. Coba lagi nanti.']);
    }

    public function test_inconsistent_allergy_selection_is_rejected_without_upstream_call(): void
    {
        Http::fake();
        $this->postJson('/ai/recommendations/hybrid', [
            'target_kalori_id' => 1, 'prioritas_id' => 2,
            'status_alergi' => false, 'alergen_ids' => [3],
        ])->assertUnprocessable();
        Http::assertNothingSent();
    }

    public function test_upstream_unavailable_is_returned_as_safe_503(): void
    {
        Http::fake(['ai.example.test/*' => Http::response(['detail' => 'internal detail'], 503)]);
        $this->getJson('/ai/reference-data')->assertStatus(503)
            ->assertJsonPath('message', 'Layanan rekomendasi sementara tidak tersedia.');
    }
}
