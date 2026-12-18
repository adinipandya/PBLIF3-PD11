<?php

namespace Tests\Feature;

use Illuminate\Support\Facades\Http;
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
            'versi_model' => 'CBF-only', 'metode_digunakan' => 'content_based_fallback',
            'fallback_digunakan' => true, 'jumlah_kandidat' => 0, 'kandidat' => [],
            'peringatan' => 'Demonstration catalog.',
        ])]);

        $payload = ['target_kalori_id' => 1, 'prioritas_id' => 2, 'status_alergi' => true, 'alergen_ids' => [3]];
        $this->postJson('/ai/recommendations/hybrid', $payload)
            ->assertOk()->assertJsonPath('versi_model', 'CBF-only')->assertJsonPath('fallback_digunakan', true);

        Http::assertSent(fn ($request) => $request->hasHeader('X-API-Key')
            && $request->data() === $payload);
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
