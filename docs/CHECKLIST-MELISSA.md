# Checklist de execuções reais (para a Melissa)

Objetivo: rodar com provedor real, modelo local ou Docker o que o livro só pôde rodar com o provedor simulado, e devolver os resultados para trocar as etiquetas `revisado` por `executado` na edição 1.1.

Regras: use chaves de teste com limite de gasto baixo; nunca faça commit do `.env`; copie a saída **inteira** e sem edição; anote versão do modelo, data e custo.

## Preparação
- [ ] `git clone` e `git checkout edicao-1.0`; `cp .env.example .env` e preencha só o que for usar
- [ ] `make up` (PostgreSQL com pgvector) e conferir `SELECT extversion FROM pg_extension WHERE extname='vector'` (0.8.7 ou superior)
- [ ] `AURORA_PROVEDOR=openai|anthropic|google|ollama` conforme o laboratório

## Laboratórios e projetos
| Item | O que rodar | O que devolver |
| --- | --- | --- |
| Cap. 4 e 5 | os laboratórios com um provedor real e, no 5, Ollama com um modelo local | saída completa, modelo, tempo, custo |
| Cap. 7 | regravar as respostas dos prompts versionados com modelo real | `versoes.lock` e diferenças em relação às respostas simuladas |
| Cap. 9 a 12 | cliente Node, versão Laravel, saídas estruturadas e chamada de ferramentas com provedor real | saída e erros de esquema, se houver |
| Cap. 14 | RAG com embeddings reais no PostgreSQL | notas de relevância e perguntas sem resposta |
| Cap. 15 | ajuste fino (máquina com disco e, se possível, GPU) | métricas antes e depois |
| Cap. 16 | n8n em Docker (`--profile automacao`) | exportação do fluxo e execução |
| Cap. 17 a 20 | agentes com modelo real | transcrições, custo, motivo de parada |
| Cap. 22 | avaliações (`evals/`) com modelo real | placar e casos que falharam |
| Cap. 23 e 25 | testes que dependem de Docker (1 no cap. 23, 2 no cap. 25) | resultado do `pytest` |
| Projetos 1 a 6 | `make proj-N` com `--gravar` e provedor real; no 6, o `ensaio.sh` | gravações, números e custo |

## Devolução
Uma pasta `resultados-AAAA-MM-DD/` com um arquivo por item (saída bruta) e um `LEIAME.md` com versão do modelo, data e custo. Com isso, a skill de atualização troca a etiqueta, atualiza os números e gera a edição 1.1.
