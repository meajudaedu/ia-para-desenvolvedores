# Distribuidora Aurora (empresa fictícia)

A Aurora é uma distribuidora de médio porte de produtos de limpeza, descartáveis e papelaria
para empresas. Ela existe só neste livro: nomes, clientes, números e documentos são inventados.

Todos os laboratórios resolvem um problema dela, e o Projeto 6 junta as soluções numa
plataforma multiempresa.

| Pasta | Conteúdo |
| --- | --- |
| `dados/` | esquema e dados iniciais do ERP: clientes, produtos, estoque, pedidos e títulos |
| `documentos/` | documentação técnica, manual do colaborador e documentos fiscais de exemplo |
| `chamados/` | chamados de suporte e atendimento, rotulados |

O SQL de `dados/` roda no SQLite (capítulos iniciais) e no PostgreSQL (do capítulo 13 em diante).
No Docker Compose, os arquivos são executados na criação do banco, em ordem alfabética.
