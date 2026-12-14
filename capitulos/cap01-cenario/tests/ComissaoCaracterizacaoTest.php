<?php
// Testes de caracterização: registram o que o código FAZ hoje, não o que deveria fazer.
// Rodam contra o legado e contra a versão refatorada; os dois precisam passar.

use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

require_once __DIR__ . '/../legado/comissoes.php';
require_once __DIR__ . '/../src/Comissao.php';

final class ComissaoCaracterizacaoTest extends TestCase
{
    public static function casos(): array
    {
        // [venda, tipo, meta, dias de atraso, comissão esperada]
        return [
            'interno abaixo da meta' => [8000.00, 1, 10000.00, 0, 240.00],
            'interno na meta' => [10000.00, 1, 10000.00, 0, 300.00],
            'interno acima da meta' => [15000.00, 1, 10000.00, 0, 550.00],
            'repres. sem bônus' => [11000.00, 2, 10000.00, 0, 550.00],
            'repres. 120% exatos' => [12000.00, 2, 10000.00, 0, 600.00],
            'repres. com bônus' => [12500.00, 2, 10000.00, 0, 1125.00],
            'outro tipo' => [10000.00, 3, 10000.00, 0, 100.00],
            'tipo vem como texto' => [8000.00, '1', 10000.00, 0, 240.00],
            'atraso de 1 dia' => [8000.00, 1, 10000.00, 1, 216.00],
            'atraso de 30 dias' => [8000.00, 1, 10000.00, 30, 216.00],
            'atraso de 31 dias' => [8000.00, 1, 10000.00, 31, 120.00],
            'arredondamento' => [3333.33, 1, 10000.00, 0, 100.00],
        ];
    }

    #[DataProvider('casos')]
    public function testLegado(float $venda, int|string $tipo, float $meta, int $atraso, float $esperado): void
    {
        $this->assertSame($esperado, calcComissao($venda, $tipo, $meta, $atraso));
    }

    #[DataProvider('casos')]
    public function testRefatorado(float $venda, int|string $tipo, float $meta, int $atraso, float $esperado): void
    {
        $tipoEnum = Aurora\Comissao\TipoVendedor::doLegado($tipo);
        $comissao = Aurora\Comissao\Comissao::calcular($venda, $tipoEnum, $meta, $atraso);
        $this->assertSame($esperado, $comissao);
    }
}
