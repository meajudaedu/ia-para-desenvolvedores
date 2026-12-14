# Padrões de código

## Python
Python 3.14, dependências gerenciadas com uv e versões fixadas no `uv.lock`. Tipos nas assinaturas públicas. Funções de regra de negócio são puras: recebem valores e devolvem valores, sem acessar banco ou rede.

## Dinheiro
Valores em dinheiro são `Decimal`, nunca `float`. Arredonde para centavos com `quantize(Decimal("0.01"), ROUND_HALF_UP)` no fim do cálculo, uma vez só. Percentuais também são `Decimal` (5% é `Decimal("0.05")`).

## SQL
Consultas sempre com parâmetros (`execute(sql, (valor,))`). Nunca monte SQL com f-string, `format` ou concatenação, nem para valores que parecem seguros. Migrações ficam em `aurora/dados`, numeradas.

## PHP
PHP 8.4 com `declare(strict_types=1)` em todo arquivo. Regras de negócio novas entram em classes testadas com PHPUnit antes de qualquer mudança no legado.

## Testes
Todo comportamento alterado ganha teste. Testes com pytest, nomes em português dizendo a regra que provam, e fronteiras de faixa testadas dos dois lados (9 e 10 unidades, por exemplo).

## Logs
Nenhum dado de cliente em log: nada de CNPJ, nome, e-mail, telefone ou valor de pedido. Registre o identificador interno do pedido e o código do erro.
