<?php
// Comissões dos vendedores. Escrito em 2017, sem testes e sem documentação.
// Quem escreveu já não trabalha na Aurora.

function calcComissao($v, $tipo, $meta, $atraso = 0)
{
    $c = 0;
    if ($tipo == 1) { // interno
        if ($v > $meta) {
            $c = $v * 0.03 + ($v - $meta) * 0.02;
        } else {
            $c = $v * 0.03;
        }
    } elseif ($tipo == 2) { // representante
        $c = $v * 0.05;
        if ($v > $meta * 1.2) $c = $c + 500;
    } else {
        $c = $v * 0.01;
    }
    if ($atraso > 30) $c = $c * 0.5;
    elseif ($atraso > 0) $c = $c * 0.9;
    return round($c, 2);
}
