# Soluções dos exercícios

### Capítulo 8
1. Prompt engineering é escrever bem a instrução. Context engineering é decidir, a cada chamada, quais informações acompanham a instrução e em que ordem.
2. Porque uma resposta sem as regras parece certa e está errada, como a comissão de R$ 7.000,00 do assistente do Lucas. Um erro na hora da montagem é visível e pode ser corrigido; um corte silencioso, não.
3. 200.000 × 0,9 − 4.000 = 176.000 tokens.
4. Porque perguntas curtas dependem da anterior ("e para o representante?"). Sozinhas, não têm palavras suficientes para achar o trecho certo.
5. Do menos para o mais relevante, de modo que o melhor trecho fique logo antes do estado da tarefa e da pergunta. Informação no meio de um contexto longo tende a ser menos aproveitada.
6. Vantagem: preserva decisões e fatos que o resumo extrativo corta. Risco: custa uma chamada e pode registrar como decidido algo que não foi, e o erro se repete nos resumos seguintes.
Desafio: resposta aberta; espera-se um resumo guardado fora do montador (por exemplo, num objeto de sessão), atualizado com os turnos que saíram dos recentes desde a última pergunta, e um teste com `ProvedorSimulado` que conta `len(provedor.chamadas)` ao longo de várias perguntas.
