# Soluções dos exercícios

### Capítulo 11
1. Só a escolha: o modelo decide qual ferramenta pedir e com quais argumentos. Definir, validar, executar e devolver o resultado são da aplicação. Isso importa porque o modelo nunca executa nada: toda permissão e toda validação ficam no código, que o modelo não tem como pular.
2. Porque o usuário vem da sessão, não da conversa. Se fosse argumento, o modelo poderia preenchê-lo com outro nome, por engano ou por uma instrução escrita na conversa.
3. Na função `_dono`, chamada pela ferramenta `listar_pedidos` antes da consulta: ela busca o vendedor do cliente 1, vê que não é o Rafael e levanta `SemPermissao`, que volta ao modelo como erro.
4. Porque o modelo costuma conseguir consertar: corrige o argumento e pede de novo, ou explica ao usuário por que não conseguiu. No laboratório, o roteiro do Tiago pediu `codigo` em vez de `sku`, recebeu o erro e corrigiu na chamada seguinte.
5. Porque entre a solicitação e a aprovação o mundo muda: o cliente pode ter mudado de carteira, o produto pode ter saído do catálogo, a quantidade pode já não fazer sentido. A aprovação confere de novo com o usuário que pediu e só então grava.
6. Evita o ciclo sem fim, que gasta tokens e chamadas ao ERP sem limite. Exemplo: um modelo que pede a mesma consulta em loop, ou uma conversa montada para consultar cliente por cliente a base inteira; no sexto passo o ciclo para com uma resposta honesta.
Desafio: resposta aberta; espera-se `reservar_estoque` tratada como escrita (ela muda o estoque disponível para outros), registrada como solicitação, com a aprovação conferindo de novo o estoque e recusando quando ele não bastar, um roteiro escrito à mão e testes de carteira, de SKU inexistente e de estoque insuficiente na hora de aprovar.
