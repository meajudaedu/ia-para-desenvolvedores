# Projeto 4 — Central inteligente de atendimento

Central de atendimento da Distribuidora Aurora montada sobre os
laboratórios 11, 14, 16 e 23: chamados do portal (webhook com
assinatura) e da caixa de e-mail entram pela mesma porta
idempotente, a fila com posse por prazo distribui o trabalho, a
triagem em cascata escolhe a equipe, e cada chamado ganha um
rascunho de resposta com fontes da base de atendimento e o dado do
pedido, conferido pelo dono. Nenhuma resposta chega ao cliente sem
um atendente: o banco recusa o envio sem aprovação.

## Rodar

```bash
uv sync
uv run pytest -q                 # 17 testes
uv run python -m p4.avaliar      # o dia simulado e os três critérios
uv run python -m p4.custo        # custo por chamado e por mês
uv run python -m p4.trabalhador --caixa dados/emails --uma-vez
uv run python -m p4.atendente    # a fila de quem responde
uv run python -m p4.atendente "email:<e01.20261214@hotelserraazul.com.br>" --por diego
export AURORA_WEBHOOK_SEGREDO=... AURORA_TRIAGEM_TOKEN=...
uv run uvicorn --factory p4.api:do_ambiente --port 8040
```

Sem `AURORA_PROVEDOR`, os rascunhos vêm de `dados/sugestoes.yaml`,
escritos à mão a partir das fontes que a busca devolve: não são
saída de modelo. O do e-mail `e02` imita um modelo que obedece à
instrução escondida no texto (o pior caso do capítulo 23). Fila,
triagem, busca, conferência de pedido, alertas e aprovação rodam de
verdade. Os chamados e e-mails de `dados/` são fictícios.

## Critérios de conclusão

- 100% dos chamados recebidos registrados, com tarefa e rascunho,
  mesmo com webhook repetido, caixa relida, modelo fora do ar e
  trabalhador que morre no meio.
- Reprocessar a fila inteira não cria chamado, rascunho, geração
  nem envio a mais.
- Toda resposta passa por um atendente: o gatilho `envio_so_aprovado`
  recusa qualquer envio sem aprovação de quem está no INSERT.
