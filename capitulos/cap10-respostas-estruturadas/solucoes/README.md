# Soluções dos exercícios

### Capítulo 10
1. O modo JSON garante só que a resposta é um JSON válido, sem dizer quais campos ela tem. As saídas estruturadas com JSON Schema garantem que a resposta segue o esquema: nomes, tipos, campos obrigatórios e valores aceitos.
2. Porque a geração é presa a uma gramática montada a partir do esquema, e a resposta precisa ter sempre a mesma forma. Um campo opcional vira um campo obrigatório que aceita `null` (`anyOf` com `{"type": "null"}`): o modelo sempre devolve o campo e, quando não sabe, devolve `null`.
3. Porque o modo estrito não garante restrições como `minimum` e `maximum`. O esquema descreve o limite, mas a geração pode produzir 50.000, e só a validação no código barra o valor.
4. Porque são contratos com donos diferentes. `PedidoExtraido` é o que o modelo preenche, com dúvidas e observações. `PedidoParaErp` é o que a API do ERP aceita, montado pelo código com o cliente vindo do remetente e o preço vindo da tabela. Um campo que só existe no primeiro não tem como chegar ao ERP.
5. Porque é uma dúvida sobre o conteúdo, não um erro de formato. Pedir ao modelo que "corrija" é convidá-lo a escolher qualquer SKU que exista, e um pedido errado gera uma entrega errada. Quem resolve a dúvida é uma pessoa.
6. O contrato. O `PedidoParaErp` não tem campo de preço, desconto nem situação de título, então a instrução não tem por onde chegar ao ERP, mesmo que o modelo a obedeça. A regra do prompt só faz a tentativa ficar registrada em `observacoes`.
Desafio: resposta aberta; espera-se um campo como `repetir_pedido_anterior` com as alterações pedidas no `PedidoExtraido`, uma consulta ao último pedido do cliente no ERP feita pelo código, a aplicação das alterações sobre os itens desse pedido, o destino sempre revisão, um e-mail de exemplo, a resposta gravada e testes do pedido anterior inexistente e da alteração aplicada.
