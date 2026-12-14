<?php

namespace Tests\Feature;

use App\Ai\Agents\AssistenteComercial;
use App\Models\ChaveAplicacao;
use App\Models\ConsumoIa;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Laravel\Ai\Exceptions\RateLimitedException;
use Tests\TestCase;

class ApiDeIaTest extends TestCase
{
    use RefreshDatabase;

    private string $chave = 'aur_teste_123';

    protected function setUp(): void
    {
        parent::setUp();
        config(['aurora.preco' => ['entrada' => 1.0, 'saida' => 4.0]]);
        ChaveAplicacao::create(['hash' => hash('sha256', $this->chave),
            'empresa' => 'aurora', 'usuario' => 'lucas']);
    }

    private function perguntar(string $chave, string $texto = 'Quanto custa o detergente?')
    {
        return $this->withToken($chave)
            ->postJson('/api/v1/respostas', ['texto' => $texto]);
    }

    public function test_chave_errada_recebe_401_e_nao_chama_o_modelo(): void
    {
        AssistenteComercial::fake();
        $this->perguntar('aur_errada')->assertStatus(401);
        AssistenteComercial::assertNeverPrompted();
    }

    public function test_resposta_grava_consumo_da_empresa(): void
    {
        AssistenteComercial::fake(['A caixa sai por R$ 89,90.']);
        $this->perguntar($this->chave)->assertOk()
            ->assertJsonPath('texto', 'A caixa sai por R$ 89,90.');
        AssistenteComercial::assertPrompted('Quanto custa o detergente?');
        $this->assertSame(1, ConsumoIa::where('empresa', 'aurora')->count());
    }

    public function test_texto_grande_demais_e_recusado(): void
    {
        AssistenteComercial::fake();
        $this->perguntar($this->chave, str_repeat('x', 4001))->assertStatus(422);
        AssistenteComercial::assertNeverPrompted();
    }

    public function test_orcamento_esgotado_recebe_429(): void
    {
        AssistenteComercial::fake();
        ConsumoIa::create(['empresa' => 'aurora', 'usuario' => 'lucas',
            'tokens_entrada' => 0, 'tokens_saida' => 0, 'custo_usd' => 5]);
        $this->perguntar($this->chave)->assertStatus(429);
        AssistenteComercial::assertNeverPrompted();
    }

    public function test_limite_de_taxa_e_repetido(): void
    {
        $tentativas = 0;
        AssistenteComercial::fake(function () use (&$tentativas) {
            if (++$tentativas === 1) {
                throw new RateLimitedException('limite');
            }

            return 'ok';
        });
        $this->perguntar($this->chave)->assertOk()->assertJsonPath('texto', 'ok');
        $this->assertSame(2, $tentativas);
    }

    public function test_fluxo_responde_em_sse(): void
    {
        AssistenteComercial::fake(['A caixa sai por R$ 89,90.']);
        $r = $this->withToken($this->chave)
            ->post('/api/v1/respostas/fluxo', ['texto' => 'Preço?'], ['Accept' => 'application/json']);
        $r->assertOk();
        $this->assertStringStartsWith('text/event-stream', $r->headers->get('Content-Type'));
        $corpo = $r->streamedContent();
        $this->assertStringContainsString('"type":"text_delta"', $corpo);
        $this->assertStringContainsString('data: [DONE]', $corpo);
        $this->assertSame(1, ConsumoIa::count());
    }
}
