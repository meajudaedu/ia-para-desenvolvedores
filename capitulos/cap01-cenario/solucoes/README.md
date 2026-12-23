# Soluções dos exercícios

### Capítulo 1
1. Desenvolver com IA: Lucas usa um assistente para escrever os testes do módulo de comissões; a IA é ferramenta do desenvolvedor e o erro aparece no código, antes da produção. Aplicação de IA: o assistente de estoque usado pelos vendedores; a IA é componente do sistema, cada chamada custa tokens e o erro chega ao usuário final.
2. O teste de caracterização registra o comportamento atual. Se o valor esperado vier da resposta do modelo e ele errar a conta, o teste passa a proteger o erro. A única fonte confiável do comportamento do legado é a execução do código antigo.
3. R$ 12.000 é exatamente 120% da meta, então não há bônus (o código exige venda acima de 120%): 5% de 12.000 = R$ 600,00. Com 31 dias de atraso, a comissão cai pela metade: R$ 300,00.
4. Basta citar dois: confiança no tom (código errado escrito com segurança); mudança silenciosa de comportamento; dependências ou funções inventadas; dados e segredos enviados para fora da empresa; atrofia da habilidade de depurar; dependência de uma ferramenta específica.
Desafio: o teste "atraso de 30 dias" passa a esperar 120,00 e falha; só então muda-se `>` para `>=` em `fatorAtraso`. Como o caso roda nas duas versões, decida que regra cada uma cumpre. Se o legado continua em uso, mude-o também e espere 120,00 nas duas. Se ele fica só como registro, mantenha 216,00 no teste dele e crie o caso de 120,00 para a versão nova. O documento de regras ganha a data e o nome de quem decidiu. A diferença para o caso do Lucas: a mudança foi pedida, testada antes e registrada.

