# Soluções dos exercícios

### Capítulo 5
1. 14 × 10⁹ × 4 / 8 bytes ≈ 6,5 GB só de pesos; com a folga de 20%, cerca de 7,8 GB.
2. Porque o modelo precisa ser carregado do disco para a memória (RAM ou VRAM) na primeira chamada; depois ele fica carregado por um tempo e as chamadas seguintes pulam essa etapa. O tempo aparece em `load_duration`.
3. Local é preferível com dados sensíveis que não podem sair da empresa e com uso offline ou volume alto e constante. API é preferível para tarefas difíceis que exigem os modelos maiores e para volumes baixos ou variáveis, em que o custo fixo de um servidor não compensa.
4. Só 60% do modelo coube na memória da GPU; o resto roda na CPU, e a geração fica lenta. Use um modelo menor ou uma quantização mais agressiva, ou reduza o contexto.
Desafio: resposta aberta; espera-se uma tabela com memória, tokens por segundo e nota do resumo, e uma escolha justificada pelo menor modelo que atinge nota 2 com velocidade aceitável.
