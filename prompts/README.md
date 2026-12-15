# prompts

Biblioteca versionada de prompts (capítulo 7), usada pelos projetos.

```
prompts/
├── versoes.lock              # hash de cada versão publicada
└── <nome>/
    ├── v1.yaml, v2.yaml      # versões; publicada não se edita
    ├── casos.yaml            # casos de regressão
    └── gravacoes/vN.yaml     # respostas gravadas por versão
```

Regras:

1. Mudou o texto? Crie `v<N+1>.yaml` com o que mudou no `changelog`.
2. Rode `uv run python -m cap07.trava --incluir` (na pasta do
   capítulo 7) para registrar a versão nova.
3. Rode a regressão com um modelo real e `--gravar` antes de
   trocar a versão usada pelo código.
4. Cifrão literal no texto do prompt se escreve `$$`.

| Prompt | Versões | Uso |
|---|---|---|
| `classificar-chamado` | 1, 2 | fila do chamado (laboratório 2) |
| `revisar-diff` | 1, 2 | revisão de pull request em JSON |
| `planejar-tarefa` | 1 | plano com critério de aceite |
| `gerar-testes` | 1 | testes pytest a partir das regras |
| `responder-com-fontes` | 1, 2 | RAG com citação das fontes (laboratórios 14 e 22) |
| `triar-chamado` | 1 | segunda opinião na triagem (laboratório 16) |
| `juiz-fundamentacao` | 1 | modelo como juiz da fundamentação (laboratório 22) |
| `revisar-branch` | 1 | revisão de branch com diff numerado (Projeto 1) |
| `condensar-pergunta` | 1 | pergunta de seguimento reescrita para a busca (Projeto 3) |
| `sugerir-resposta` | 1, 2 | rascunho de resposta ao cliente, com fontes (Projeto 4; a v2 serve a cada empresa da plataforma do Projeto 6) |
| `responder-empresa` | 1, 2 | RAG com fontes para cada empresa da plataforma (Projeto 6) |
