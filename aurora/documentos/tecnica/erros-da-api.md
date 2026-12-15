# Códigos de erro da API de pedidos

## Formato do erro
Toda resposta de erro tem o corpo `{"codigo": "...", "mensagem": "...", "request_id": "..."}`. O `request_id` é o mesmo que aparece nos logs e deve ir em qualquer chamado aberto sobre o erro.

## ERR-AUT-401
Token de serviço ausente, vencido ou revogado. Gere outro no cofre de segredos; não repita a chamada com o mesmo token.

## ERR-PED-409
Pedido duplicado. A API recebeu um `POST /pedidos` com uma `Idempotency-Key` já usada nas últimas 24 horas e devolve o pedido criado na primeira vez, sem criar outro. Quem integra deve mandar sempre a mesma chave quando repetir uma chamada que deu tempo esgotado.

## ERR-PED-422
O pedido tem um SKU inexistente, quantidade menor que 1 ou unidade diferente da do cadastro. A resposta lista os itens com problema.

## ERR-CRED-403
O cliente está com crédito bloqueado por título atrasado há mais de 15 dias. O pedido não é criado. O vendedor vê o motivo no portal e o cliente só compra à vista até regularizar.

## ERR-EST-409
Estoque insuficiente para reservar algum item no depósito escolhido. A resposta traz a quantidade disponível em cada depósito, para o vendedor oferecer outro depósito ou entrega parcial.
