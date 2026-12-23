# Capítulo 6 — Ferramentas de IA para desenvolvedores

**Laboratório 6:** um agente de programação trabalhando numa branch, com instruções do projeto
(`AGENTS.md`) e verificação automática antes da revisão humana.

```bash
uv sync
git checkout -b agente/desconto-volume
# peça ao agente a tarefa descrita no capítulo
git status && git diff HEAD             # revise, inclusive os arquivos novos
git add <arquivos revisados> && git commit -m "Desconto por volume"
uv run python ferramentas/verificar_branch.py main
```

O verificador compara `main...HEAD`: ele só enxerga o que já está em commit na branch.

A verificação reprova: trabalho direto na `main`, arquivo protegido alterado, possível segredo
no diff, diff grande demais e testes falhando. A pasta deste laboratório não depende do pacote `aurora_ia` e traz a solução pronta em
`src/aurora_precos/desconto.py`. Para fazer o laboratório com o seu agente:

```bash
cp -r capitulos/cap06-ferramentas ~/lab06 && cd ~/lab06
cp ponto_de_partida_desconto.py src/aurora_precos/desconto.py   # volta ao ponto de partida
git init -b main && git add . && git commit -m "Ponto de partida do laboratório 6"
git checkout -b agente/desconto-volume
```
