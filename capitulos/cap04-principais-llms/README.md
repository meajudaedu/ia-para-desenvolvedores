# Capítulo 4 — As principais LLMs disponíveis

**Laboratório 4:** a mesma tarefa em três modelos, com qualidade, aderência, tempo e custo.

```bash
uv sync --extra provedores
cp ../../modelos/precos.example.toml ../../modelos/precos.toml   # preencha com os preços atuais
uv run python -m cap04.comparar --precos ../../modelos/precos.toml --repeticoes 3 \
    --modelos openai:<modelo>,anthropic:<modelo>,ollama:<modelo-local>
uv run pytest -q    # testes do avaliador; não chamam nenhum modelo
```

- `src/cap04/tarefas.py`: tarefa de programação (frete), tarefa de extração (e-mail) e gabarito.
- `src/cap04/avaliar.py`: testes ocultos e nota por campo. Um processo separado não é uma sandbox:
  não rode código gerado fora de um ambiente controlado.
- `src/cap04/comparar.py`: roda tudo e imprime a tabela.
