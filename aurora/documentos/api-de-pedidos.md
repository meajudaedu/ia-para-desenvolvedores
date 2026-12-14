# API interna de pedidos

## Autenticação
Todas as rotas exigem um token de serviço no cabeçalho `Authorization: Bearer`. Tokens ficam no cofre de segredos, nunca no código.

## Consultar um pedido
`GET /pedidos/{id}` devolve o pedido com cliente, emissão, situação e itens. Situações possíveis: aberto, faturado, entregue, cancelado.

## Criar um pedido
`POST /pedidos` recebe cliente_id e uma lista de itens com sku e quantidade. O preço vem sempre da tabela; a API ignora preço enviado pelo cliente. A resposta traz o id e a situação "aberto".

## Cancelar
`POST /pedidos/{id}/cancelar` só funciona para pedidos abertos. Pedido faturado precisa de nota de devolução, feita pelo financeiro.
