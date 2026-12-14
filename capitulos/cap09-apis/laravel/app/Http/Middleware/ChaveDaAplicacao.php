<?php

namespace App\Http\Middleware;

use App\Models\ChaveAplicacao;
use App\Models\ConsumoIa;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class ChaveDaAplicacao
{
    public function handle(Request $request,
        Closure $next): Response
    {
        $token = (string) $request->bearerToken();
        $chave = ChaveAplicacao::where(
            'hash', hash('sha256', $token))->first();
        abort_if($chave === null, 401, 'chave inválida');

        $gasto = ConsumoIa::where('empresa', $chave->empresa)
            ->where('created_at', '>=', now('UTC')->startOfDay())
            ->sum('custo_usd');
        abort_if($gasto >= config('aurora.orcamento_diario'),
            429, 'orçamento diário da empresa esgotado');

        $request->attributes->set('cliente', $chave);

        return $next($request);
    }
}
