<?php

namespace App\Http\Controllers;

use App\Ai\Agents\AssistenteComercial;
use App\Models\ConsumoIa;
use Illuminate\Http\Request;
use Laravel\Ai\Exceptions\ProviderConnectionException;
use Laravel\Ai\Exceptions\ProviderOverloadedException;
use Laravel\Ai\Exceptions\RateLimitedException;
use Laravel\Ai\Responses\Data\Usage;

class RespostaController
{
    private const TRANSITORIOS = [
        RateLimitedException::class,
        ProviderOverloadedException::class,
        ProviderConnectionException::class,
    ];

    public function responder(Request $request)
    {
        $texto = $request->validate(
            ['texto' => 'required|string|max:4000'])['texto'];

        // 3 tentativas, espera de 500 ms e 1 s, só nos erros
        // que vale repetir.
        $r = retry([500, 1000],
            fn () => (new AssistenteComercial)->prompt($texto),
            when: fn ($e) => $this->transitorio($e));

        return [
            'texto' => $r->text,
            'tokens_entrada' => $r->usage->inputTokens,
            'tokens_saida' => $r->usage->outputTokens,
            'custo_usd' => $this->gravar($request, $r->usage),
        ];
    }

    public function transmitir(Request $request)
    {
        $texto = $request->validate(
            ['texto' => 'required|string|max:4000'])['texto'];

        return (new AssistenteComercial)->stream($texto)
            ->then(fn ($r) => $this->gravar($request, $r->usage));
    }

    private function transitorio(\Throwable $e): bool
    {
        foreach (self::TRANSITORIOS as $classe) {
            if ($e instanceof $classe) {
                return true;
            }
        }

        return false;
    }

    private function gravar(Request $request, Usage $uso): string
    {
        $cliente = $request->attributes->get('cliente');
        $preco = config('aurora.preco');   // US$ por milhão
        $custo = ($uso->inputTokens * $preco['entrada']
            + $uso->outputTokens * $preco['saida'])
            / 1_000_000;
        ConsumoIa::create([
            'empresa' => $cliente->empresa,
            'usuario' => $cliente->usuario,
            'tokens_entrada' => $uso->inputTokens,
            'tokens_saida' => $uso->outputTokens,
            'custo_usd' => $custo,
        ]);

        return number_format($custo, 6, '.', '');
    }
}
