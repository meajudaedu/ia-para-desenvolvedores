<?php

return [
    // Preços em US$ por milhão de tokens, da página oficial
    // do provedor, com a data da consulta. Nada no código.
    'preco' => [
        'entrada' => (float) env('AURORA_PRECO_ENTRADA', 0),
        'saida' => (float) env('AURORA_PRECO_SAIDA', 0),
    ],
    'orcamento_diario' => (float) env(
        'AURORA_ORCAMENTO_DIARIO_USD', 1.00),
];
