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
| PHP e Composer | PHP 8.4 ou 8.5, Laravel 13 (capítulos com PHP) |
| Docker e Docker Compose | atual (PostgreSQL com pgvector, Ollama, n8n) |

## Começando

```bash
git clone <endereço do repositório>
cd ia-para-desenvolvedores
cp .env.example .env          # preencha só o que for usar
make test                     # roda os testes com o provedor simulado, sem chave de API
make up                       # sobe o PostgreSQL com os dados da Aurora
```

Todos os testes passam **sem chave de API**: eles usam o provedor simulado de
`comum/python`. As chamadas reais aos provedores são ligadas pelas variáveis do `.env`.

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
- **Ilustrativo**: pseudocódigo ou trecho incompleto.

A tag `edicao-1.0` marca o código exatamente como está no livro impresso.
