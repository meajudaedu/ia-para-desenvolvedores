# Comissão de vendas

## Vendedor interno
Recebe 3% sobre a venda do mês e mais 2% sobre o que passar da meta.

## Representante
Recebe 5% sobre a venda do mês. Se a venda passar de 120% da meta, ganha um bônus fixo de R$ 500,00.

## Outros vendedores
Qualquer outro tipo de vendedor cadastrado no legado recebe 1% sobre a venda.

## Atraso no pagamento do cliente
Se o cliente pagar com atraso de 1 a 30 dias, a comissão é multiplicada por 0,9. Acima de 30 dias de atraso, a comissão cai pela metade. O valor final é arredondado para centavos.

## Onde está o código
A regra está em `capitulos/cap01-cenario/src/Comissao.php`, com testes em PHPUnit.
