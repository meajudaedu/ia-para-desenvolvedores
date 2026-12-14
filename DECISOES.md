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

## Parte I (capítulos 1 a 3) — 14/12/2026

- **Cap. 1, Lab 1:** módulo de comissões legado em PHP, testes de caracterização no formato PHPUnit 11
  (atributo `DataProvider`) e refatoração com enum e constantes. Os testes rodaram com o executor mínimo
  `ferramentas/mini-phpunit.php` (24 testes); o PHPUnit em si não rodou aqui (Packagist inacessível).
  Teste de mutação manual: trocar `>` por `>=` no atraso e no bônus faz os testes falharem.
- **Cap. 2, Lab 2:** base `aurora/chamados/chamados.csv` (660 chamados sintéticos, semente 2026, coluna
  `modelo` com a frase-modelo de origem). TF-IDF + regressão logística (scikit-learn 1.10). Divisão
  aleatória dá 1,000 de acurácia por vazamento; divisão por frase-modelo (StratifiedGroupKFold) dá 0,623.
  Critério de aceitação: pelo menos 0,60.
- **Cap. 3, Lab 3:** bancada de geração (`cap03.bancada`) e adaptadores reais em `aurora_ia.adaptadores`.
  - OpenAI: Responses API, `reasoning.effort`, `max_output_tokens`; `input_tokens` inclui o cache.
  - Anthropic: SDK 2.x sem temperature/top_p/top_k (removidos dos métodos de mensagens);
    `output_config.effort`; `input_tokens` não inclui o cache. O SDK 2.x usa o pacote `httpx2`.
  - Ollama: `/api/chat` com `options.temperature` e `options.num_predict`; tokens em
    `prompt_eval_count` e `eval_count`.
  - Adaptadores testados com os SDKs oficiais (openai 3.69.0, anthropic 2.21.0) e rede simulada.

| Item | Situação |
| --- | --- |
| Lab 1 (PHP 8.3.6, 24 testes) | executado e validado com executor mínimo; PHPUnit revisado sem execução |
| Lab 2 (5 testes) e medições | executado e validado |
| Lab 3 (5 testes) e adaptadores (6 testes) | executado e validado com rede simulada; chamadas reais revisadas sem execução |
