# Checklist de implementação

Antes de começar
- [ ] O problema está escrito em uma frase, com um número de hoje.
- [ ] Foi avaliado o que resolve sem modelo.
- [ ] Foi estimado o custo (tokens x volume x preço, com a data).
- [ ] Os dados que vão ao provedor foram listados e aprovados.

Durante
- [ ] Prompts em arquivos versionados, com versão travada.
- [ ] Saídas do modelo validadas por esquema; o modelo nunca decide sozinho o destino.
- [ ] Ferramentas com permissão no código e escrita com aprovação.
- [ ] Repetição só para erro transitório, com limite e intervalo.
- [ ] Operação que muda o mundo é idempotente.
- [ ] Limites: passos, tokens, tempo e gasto por empresa.
- [ ] Testes com o provedor simulado e conjunto dourado com modelo real.

Antes de ir para produção
- [ ] Portão de avaliação passando, com a data da medição.
- [ ] Orçamento com alerta e corte.
- [ ] Segredos fora do código, da imagem e do contexto.
- [ ] Implantação com reversão testada e backup restaurado de verdade.
- [ ] Documento de operação lido por quem vai operar.

Depois
- [ ] Revisão das respostas por amostragem, toda semana no início.
- [ ] Custo por empresa e por funcionalidade acompanhado.
- [ ] Prompt, modelo e preço revistos a cada seis meses.
