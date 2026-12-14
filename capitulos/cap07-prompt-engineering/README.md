# Capítulo 7 — Prompt Engineering

**Laboratório 7:** biblioteca versionada de prompts para as tarefas
recorrentes do time, com trava de versões e testes de regressão.

```bash
uv sync --all-extras
uv run pytest -q                                   # sem chave de API
uv run python -m cap07.trava                       # confere a trava
uv run python -m cap07.regressao revisar-diff      # casos gravados
uv run python -m cap07.regressao revisar-diff --versao 1
uv run python -m cap07.mostrar revisar-diff sql-com-fstring
```

Com um modelo de verdade (gasta tokens):

```bash
AURORA_PROVEDOR=openai uv run python -m cap07.regressao \
    revisar-diff --modelo <modelo> --gravar
```

- `src/cap07/biblioteca.py`: carrega `prompts/<nome>/vN.yaml`, confere
  as variáveis declaradas e renderiza as mensagens (exemplos no
  sistema, dados no usuário, pergunta no fim).
- `src/cap07/trava.py`: hash de cada versão publicada em
  `prompts/versoes.lock`; recusa edição de versão já publicada.
- `src/cap07/verificacoes.py`: verificações determinísticas dos
  casos (JSON, campo igual, contém, não contém, palavras).
- `src/cap07/regressao.py`: roda os casos de `casos.yaml` contra a
  gravação da versão ou contra um provedor real.
- `tests/instantaneos/`: o texto renderizado de dois casos, para
  pegar mudanças no renderizador.

**Sobre as gravações:** as respostas em `prompts/*/gravacoes/` foram
escritas à mão para testar o arnês e dizem isso no campo `origem`.
Não são saída de modelo. Grave com um modelo real usando `--gravar`;
a gravação só vale para o hash exato do arquivo do prompt.
