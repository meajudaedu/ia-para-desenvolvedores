# Soluções dos exercícios

### Capítulo 2
1. Supervisionado: prever se um cliente vai atrasar o próximo pagamento, a partir do histórico rotulado de pagamentos. Não supervisionado: agrupar clientes por padrão de compra para campanhas, sem rótulo prévio.
2. Na divisão aleatória, a mesma frase-modelo caiu no treino e no teste, só com números trocados. O classificador decorou frases em vez de aprender o assunto (vazamento de dados). O número não mede o desempenho com chamados escritos de um jeito novo, que é o que acontece em produção.
3. O treinamento da LLM já foi pago pelo provedor; quem usa por API paga a inferência, chamada a chamada, por token de entrada e de saída. O custo cresce com o volume de uso, e não com o tamanho do modelo treinado.
4. Quaisquer duas: volume muito alto com custo por item próximo de zero; necessidade de resposta em milissegundos; existência de muitos exemplos rotulados; categorias estáveis; dados que não podem sair da empresa.
Desafio: resposta aberta; espera-se a mesma divisão por frase-modelo, métricas por classe e uma regra de revisão humana (por exemplo, toda prioridade "alta" prevista é confirmada por uma pessoa).

