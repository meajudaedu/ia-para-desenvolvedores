# Inteligência Artificial para Desenvolvedores — código do livro

Código de todos os laboratórios e projetos do livro *Inteligência Artificial para
Desenvolvedores: dos fundamentos à construção de aplicações inteligentes, automações e
agentes de IA*, de Eduardo Andrade e Melissa Andrade.

Os exemplos resolvem problemas da **Distribuidora Aurora**, uma empresa fictícia
(veja `aurora/`).

## Requisitos

| Ferramenta | Versão |
| --- | --- |
| Python | 3.14 (instalado pelo `uv`) |
| uv | atual |
| Node.js | 26 LTS (capítulos com TypeScript) |
| PHP e Composer | PHP 8.3 ou superior no capítulo 1; Laravel 13 no capítulo 9 |
| Docker e Docker Compose | atual (PostgreSQL com pgvector, Ollama, n8n) |

## Começando

```bash
git clone https://github.com/meajudaedu/ia-para-desenvolvedores
cd ia-para-desenvolvedores
cp .env.example .env          # só na primeira vez; preencha o que for usar
make test                     # roda os testes com o provedor simulado, sem chave de API
make up                       # sobe o PostgreSQL com os dados da Aurora
```

Todos os testes passam **sem chave de API**: eles usam o provedor simulado de
`comum/python`. O `make test` roda só esse pacote comum. Para conferir o ambiente antes de começar
o curso, rode também o teste do capítulo 2:

```bash
cd capitulos/cap02-fundamentos
uv sync
uv run pytest -q              # espere "5 passed"
```

As chamadas reais aos provedores usam as variáveis do `.env`. Os programas não abrem esse arquivo
sozinhos: em cada terminal novo, carregue-o a partir da raiz com `set -a; . ./.env; set +a`.

O [mapa de estudo](MAPA-DE-ESTUDO.md) liga cada capítulo à pasta do código, aos exercícios e ao gabarito.

## Organização

| Pasta | Conteúdo |
| --- | --- |
| `aurora/` | a empresa fictícia: dados do ERP, documentos e chamados |
| `comum/` | código compartilhado: contrato de provedor, provedor simulado, retry, custos |
| `capitulos/` | um laboratório por capítulo (`cap01-…` a `cap26-…`), com `solucoes/` |
| `projetos/` | os seis projetos da Parte VIII |
| `prompts/`, `evals/` | biblioteca de prompts (cap. 7) e avaliações (cap. 22) |
| `modelos/` | templates do Apêndice D |
| `diagramas/` | fontes Mermaid das figuras |
| `DECISOES.md` | registro de decisões técnicas, versões e dependências entre capítulos |

## Etiquetas do código no livro

- **Executado e validado**: rodou, e a saída mostrada no livro é a real.
- **Revisado sem execução**: conferido contra a documentação oficial, sem rodar.
- **Ilustrativo**: mostra uma ideia; não é para rodar como está.
- **Sem etiqueta**: comandos para você rodar, sem mostrar a saída.

A tag `edicao-1.0` marca o código exatamente como está no livro impresso.
