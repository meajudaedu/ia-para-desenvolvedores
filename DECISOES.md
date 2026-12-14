# Registro de decisões

Guardado capítulo a capítulo: tecnologias, versões, conceitos apresentados e dependências.

## Base do repositório — 14/12/2026

- Python 3.14 como linguagem principal; `uv` para ambientes e dependências.
- Pacote `comum/python` (`aurora_ia`) com o contrato `ProvedorLLM`, o provedor simulado,
  repetição com backoff exponencial e jitter (respeitando Retry-After), cálculo de custo
  e registro de consumo por empresa e usuário, e o carregador do ERP da Aurora em SQLite.
- Erros: 408, 429 e 5xx são transitórios (repetir); os demais 4xx são permanentes (não repetir).
- Tokens normalizados: entrada cobrada a preço cheio, entrada lida do cache e saída.
- Preços fora do código, num arquivo com data de consulta.
- Dados da Aurora em SQL portável (SQLite e PostgreSQL); PostgreSQL 18 com pgvector 0.8.7 ou superior.
- Testes de todos os laboratórios rodam sem chave de API.

| Item | Situação |
| --- | --- |
| `comum/python` (15 testes) | executado e validado em Python 3.14.6 |
| SQL da Aurora no SQLite | executado e validado |
| SQL da Aurora no PostgreSQL, `compose.yaml`, CI | revisado sem execução |
