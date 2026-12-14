<?php

declare(strict_types=1);

namespace Aurora\Comissao;

enum TipoVendedor: int
{
    case Interno = 1;
    case Representante = 2;
    case Outro = 3;

    /** O legado aceita qualquer valor; tudo que não é 1 nem 2 cai na regra "outro". */
    public static function doLegado(int|string $codigo): self
    {
        return self::tryFrom((int) $codigo) ?? self::Outro;
    }
}

final class Comissao
{
    private const PERCENTUAL_INTERNO = 0.03;
    private const PERCENTUAL_INTERNO_EXCEDENTE = 0.02;
    private const PERCENTUAL_REPRESENTANTE = 0.05;
    private const GATILHO_BONUS_REPRESENTANTE = 1.2;   // venda acima de 120% da meta
    private const BONUS_REPRESENTANTE = 500.00;
    private const PERCENTUAL_OUTROS = 0.01;
    private const ATRASO_GRAVE_DIAS = 30;              // acima disso, corta pela metade
    private const FATOR_ATRASO_GRAVE = 0.5;
    private const FATOR_ATRASO_LEVE = 0.9;

    public static function calcular(float $venda, TipoVendedor $tipo, float $meta, int $diasAtraso = 0): float
    {
        $base = match ($tipo) {
            TipoVendedor::Interno => self::interno($venda, $meta),
            TipoVendedor::Representante => self::representante($venda, $meta),
            TipoVendedor::Outro => $venda * self::PERCENTUAL_OUTROS,
        };

        return round($base * self::fatorAtraso($diasAtraso), 2);
    }

    private static function interno(float $venda, float $meta): float
    {
        $excedente = max(0.0, $venda - $meta);
        return $venda * self::PERCENTUAL_INTERNO + $excedente * self::PERCENTUAL_INTERNO_EXCEDENTE;
    }

    private static function representante(float $venda, float $meta): float
    {
        $comissao = $venda * self::PERCENTUAL_REPRESENTANTE;
        if ($venda > $meta * self::GATILHO_BONUS_REPRESENTANTE) {
            $comissao += self::BONUS_REPRESENTANTE;
        }
        return $comissao;
    }

    private static function fatorAtraso(int $dias): float
    {
        return match (true) {
            $dias > self::ATRASO_GRAVE_DIAS => self::FATOR_ATRASO_GRAVE,
            $dias > 0 => self::FATOR_ATRASO_LEVE,
            default => 1.0,
        };
    }
}
