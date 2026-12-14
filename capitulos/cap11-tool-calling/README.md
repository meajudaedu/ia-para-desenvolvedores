# Laboratório 11: ferramentas com aprovação

Assistente comercial que consulta clientes, produtos, estoque e
pedidos do ERP fictício por meio de ferramentas, e que só registra
pedidos para aprovação de um gerente.

```bash
cd capitulos/cap11-tool-calling
uv sync
uv run pytest -q
uv run python -m cap11.assistente --usuario marina \
  "O Hotel Serra Azul quer 20 galões de detergente neutro. Tem estoque em Goiânia? Se tiver, já deixa o pedido encaminhado."
uv run python -m cap11.aprovar
uv run python -m cap11.aprovar 1 --por helena
```

Sem `AURORA_PROVEDOR`, o assistente usa respostas escritas à mão
(`src/cap11/roteiros.py`), que imitam os pedidos de ferramenta de
um modelo. Elas não são saídas de modelo. Para usar um modelo
real, defina `AURORA_PROVEDOR`, `AURORA_MODELO` e a chave do
provedor (veja `.env.example` na raiz). O banco fica em
`aurora.sqlite`; apague o arquivo para recomeçar.

Usuários: `marina`, `rafael`, `tiago` (vendedores, veem só a
própria carteira) e `helena` (gerente, vê tudo e aprova).
