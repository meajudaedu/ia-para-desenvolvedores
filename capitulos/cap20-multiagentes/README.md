# Laboratório 20: equipe de agentes com entrega verificável

Um coordenador escrito em código conduz quatro especialistas
(analista de requisitos, desenvolvedor, testador e revisor) numa
demanda da Helena, dentro de um repositório Git criado na hora
(`trabalho/D-xx/aurora-frete`). Cada especialista tem ferramentas
e pastas próprias; o coordenador faz os commits no ramo
`demanda/D-xx`, roda os testes por conta própria, devolve o
trabalho quando falha e para quando acabam as rodadas ou o
orçamento. Nada é mesclado em `main`, enviado ou publicado.

| Papel | Escreve em | Entrega |
|---|---|---|
| analista | `docs/demandas/` | critérios de aceitação e dúvidas |
| desenvolvedor | `src/` | a alteração, com resumo do commit |
| testador | `tests/` | testes por critério e o resultado |
| revisor | nada | aprovação ou pedido de mudanças |

```bash
cd capitulos/cap20-multiagentes
uv sync
uv run pytest -q
uv run python -m cap20.equipe --demanda D-42   # termina pronta
uv run python -m cap20.equipe --demanda D-43   # para em 2 rodadas
cd trabalho/D-42/aurora-frete && git log --oneline main..
```

Os passos dos especialistas vêm de `roteiros.py`, escritos à mão
para imitar o que um modelo pediria; não são saídas de modelo.
Os arquivos, os commits, os testes do projeto e as recusas de
permissão são reais. Para usar um modelo, troque a fábrica de
provedores passada ao `Coordenador` por uma que devolva o provedor
do capítulo 9 para cada papel.
