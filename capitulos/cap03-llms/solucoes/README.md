# Soluções dos exercícios

### Capítulo 3
1. O modelo não guarda memória entre chamadas. A aplicação reenvia a conversa inteira a cada mensagem, e a nova pergunta paga os tokens de todas as anteriores. O cache de prompt reduz esse custo.
2. No pré-treinamento, o modelo aprende a prever o próximo token lendo uma enorme quantidade de texto; ganha conhecimento de língua, código e fatos. No pós-treinamento, é ajustado com instruções, boas respostas e avaliações, e aprende a se comportar como assistente: seguir pedidos, responder no formato certo e recusar o que é perigoso.
3. Temperatura zero não garante respostas iguais, porque detalhes de execução no provedor também mudam o resultado; além disso, vários modelos comerciais nem aceitam temperatura. Estabilidade vem de instruções claras, formato de saída validado e testes que toleram variação.
4. Por ferramenta. O treino não conhece o preço atual da Aurora e pode alucinar um valor; o contexto funciona só se alguém colar a tabela, que envelhece; a ferramenta consulta o ERP no momento da pergunta.
5. Para a mesma tarefa, a conta sobe cerca de 30%, mesmo com o preço por token igual. Por isso a comparação deve ser feita pelo custo por tarefa.
Desafio: espera-se observar que, em esforço alto, limites baixos de saída produzem resposta vazia ou cortada, porque os tokens de raciocínio consomem o limite antes da resposta final.

