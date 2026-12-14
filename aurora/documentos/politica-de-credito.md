# Política de crédito

## Limite por cliente
Cada cliente tem um limite de crédito (coluna `limite_credito` da tabela `clientes`). O limite cobre a soma dos títulos a receber em aberto mais o pedido novo.

## Pedido acima do limite
Pedido que passa do limite não é recusado: entra com a situação "aberto" e fica aguardando liberação do financeiro, que responde em até um dia útil.

## Títulos atrasados
Cliente com título atrasado há mais de 15 dias só compra à vista até regularizar. O vendedor é avisado no portal.
