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

## Parte II (capítulos 4 a 6) — 14/12/2026

- **Fichas de modelos (cap. 4):** dados das páginas oficiais de modelos e preços consultadas em
  14/12/2026; Meta (Muse) e parte do Qwen vieram de imprensa especializada, indicado no texto.
  Células sem dado oficial ficam como "não verificado" ou "não consultado".
- **Cap. 4, Lab 4:** avaliação automática por testes ocultos (frete) e por campos (extração).
  Código gerado roda em processo separado com `python -I` e tempo limite; isso não é sandbox.
  A comparação real depende de chaves de API e não foi executada no ambiente de produção do livro.
- **Cap. 5, Lab 5:** cliente do Ollama sobre `/api/tags`, `/api/ps` e `/api/chat`; durações em
  nanossegundos; tokens por segundo = `eval_count` / `eval_duration`. Ollama simulado nos testes;
  a execução com modelo real ficou revisada sem execução (sem acesso a ollama.com no ambiente).
- **Cap. 6, Lab 6:** `verificar_branch.py` compara `main...HEAD`; protege `tabela_oficial.py`,
  `AGENTS.md` e `ferramentas/`. Os dois cenários do livro (aprovado e reprovado) foram executados
  numa cópia do laboratório com commits que simulam o trabalho de um agente.
- **Código dos trechos do livro:** formatado em até 66 colunas para caber na página sem quebra.

| Item | Situação |
| --- | --- |
| Lab 4 (7 testes do avaliador) | executado e validado; comparação com modelos reais revisada sem execução |
| Lab 5 (4 testes) | executado e validado com Ollama simulado; execução com modelo real revisada |
| Lab 6 (13 testes) e cenários do verificador | executado e validado |

## Parte III (capítulos 7 e 8) — 14/12/2026

- **Cap. 7, Lab 7:** prompts em YAML na pasta `prompts/`, um arquivo por versão, com variáveis
  declaradas e `string.Template` (cifrão literal escrito `$$`). Exemplos e contraexemplos vão no
  sistema, entre tags. `versoes.lock` guarda o SHA-256 de cada versão publicada; versão publicada
  não se edita. Regressão com verificações determinísticas (JSON, igualdade, contém, limites).
- **Gravações de `prompts/gravacoes/`:** escritas à mão para testar o arnês, e marcadas assim no
  campo `origem`. Não são saída de modelo; grave com um modelo real usando `--gravar`.
- **Cap. 8, Lab 8:** montador com orçamento = janela × (1 − margem) − reserva de saída. Regras e
  pergunta são obrigatórias; estado, última troca, documentos (BM25 por seção, nota ≥ 50% da
  melhor), turnos recentes, memória e resumo entram por prioridade. Documentos em ordem crescente
  de relevância, pergunta no fim. Contadores da Anthropic e da OpenAI testados com os SDKs oficiais
  e rede simulada.
- **Documentação fictícia:** `aurora/documentos/` repete as regras do código dos capítulos 1
  (comissão), 4 (frete) e 6 (desconto).
- **Fatos de cache, compactação e contexto longo:** páginas oficiais consultadas em 14/12/2026.
- **Diagramas:** fontes Mermaid das figuras 7.1, 7.2, 8.1 e 8.2 em `diagramas/`.

| Item | Situação |
| --- | --- |
| Lab 7 (26 testes), trava e regressão com gravações | executado e validado |
| Lab 7, regressão com modelo real e `--gravar` | revisado sem execução (sem chave de API) |
| Lab 8 (19 testes) e relatórios do montador | executado e validado |
| Lab 8, `--perguntar` com modelo real | revisado sem execução (sem chave de API) |

## Parte IV (capítulos 9 a 12) — 14/12/2026

- **Comum:** `Mensagem` e `Resposta` ganharam anexos, chamadas e resultados de ferramenta, motivo
  de parada e itens próprios do provedor; `gerar` aceita `esquema=` (saída estruturada estrita) e
  `ferramentas=`; `esquemas.estrito()` converte um esquema do Pydantic para o modo estrito. Os
  adaptadores criam os SDKs com `max_retries=0` e tempo limite de `AURORA_TIMEOUT_SEGUNDOS`: a
  repetição fica só em `com_retry`.
- **Cap. 9, Lab 9:** API intermediária em FastAPI. Chave da aplicação com prefixo `aur_`, guardada
  só como hash SHA-256; orçamento diário por empresa; repetição só de erros transitórios; no
  streaming (SSE), o primeiro pedaço é buscado numa dependência, antes de a resposta começar, e
  nunca se repete depois dele. Cliente Node em `cliente/` e a mesma API em Laravel 13 com
  `laravel/ai` em `laravel/`.
- **Cap. 10, Lab 10:** extrator de pedidos por e-mail com dois contratos (`PedidoExtraido`, do
  modelo; `PedidoParaErp`, montado pelo código, sem preço nem desconto). Uma correção com a lista
  de erros; depois disso, revisão. SKU, unidade e regras do ERP conferidos no código.
- **Cap. 11, Lab 11:** ferramentas com esquema estrito, usuário vindo da sessão, permissão por
  carteira dentro de cada função, erro de ferramenta devolvido ao modelo, escrita registrada como
  solicitação e aprovada por um gerente (não por quem pediu), com revalidação; auditoria e limite
  de seis passos.
- **Cap. 12, Lab 12:** triagem de nota, boleto e comprovante com anexo e esquema; conferência por
  dígitos verificadores (CNPJ alfanumérico, chave de acesso, linha digitável), fator de vencimento
  reiniciado em 22/02/2025 e cruzamentos. Comprovante vai para conciliação. Versão com OCR
  (Tesseract) para comparar. Documentos de exemplo sintéticos, gerados com Pillow; banco fictício
  (999) e CNPJs que não pertencem a empresas reais.
- **Prompts novos:** `extrair-pedido/v1` e `triar-documento/v1`, travados em `versoes.lock`. As
  gravações deles e os roteiros do cap. 11 **foram escritos à mão** e não são saída de modelo;
  grave de novo com um modelo real.
- **Fatos de API, saídas estruturadas, ferramentas, visão, PDF, áudio e documentos fiscais:**
  páginas oficiais consultadas em 14/12/2026.
- **Diagramas:** fontes Mermaid das figuras 9.1, 10.1, 11.1, 11.2 e 12.1 em `diagramas/`.

| Item | Situação |
| --- | --- |
| Comum (34 testes) | executado e validado |
| Lab 9 em FastAPI (14 testes), curl e cliente Node contra a API | executado e validado, com provedor simulado |
| Lab 9 em Laravel (6 testes com `AssistenteComercial::fake()`) | executado num projeto Laravel 13 montado neste ambiente |
| Lab 9, `instalar.sh` e job `laravel` do CI | revisado sem execução |
| Chamadas diretas aos provedores (curl, SDKs, cap. 9) | revisado sem execução (sem chave de API) |
| Lab 10 (19 testes) e extração com gravações | executado e validado |
| Lab 11 (20 testes) e roteiros escritos à mão | executado e validado |
| Lab 12 (25 testes) e triagem com leituras escritas à mão | executado e validado |
| Lab 12, comparação com OCR (Tesseract 5.3.4) | executado com OCR real |
| Validador de boleto | conferido com o leiaute de cobrança de um banco (v36) e exemplos sintéticos, não com boletos reais |
| Labs 10 a 12 com modelo real | revisado sem execução (sem chave de API) |

## Parte V (capítulos 13 a 15) — 14/12/2026

- **Ambiente:** Python 3.14.11, PostgreSQL 18.7 com pgvector 1.0.0 (imagem `pgvector/pgvector:pg18`
  no `compose.yaml`), CPU de 4 núcleos, sem GPU. Versões do PyPI em 14/12/2026: torch 2.15.0,
  transformers 5.27.1, sentence-transformers 6.3.0, peft 0.22.0, pgvector 0.5.1, psycopg 3.3.10.
- **Modelos locais:** o Hugging Face não estava acessível no ambiente de execução. Os três modelos
  usados (`paraphrase-multilingual-MiniLM-L12-v2`, `paraphrase-multilingual-mpnet-base-v2` e
  `bge-reranker-v2-m3`, todos Apache 2.0) foram copiados das imagens Docker oficiais de módulos da
  Weaviate, que trazem os mesmos pesos, e apontados por caminho local
  (`AURORA_EMBEDDINGS_MODELO`, `AURORA_RERANKER_MODELO`, `AURORA_MODELO_BASE`). O livro mostra os
  nomes do Hugging Face, que é o que o leitor vai usar.
- **Cap. 13, Lab 13:** documentação técnica fictícia em `aurora/documentos/tecnica/` (12
  documentos, 75 trechos por seção). Embedders local, Ollama, OpenAI e simulado atrás da mesma
  interface; nome do modelo gravado com cada vetor e mistura recusada. Busca por palavras (BM25),
  vetorial, híbrida (RRF, k = 60) e com reranker; 42 perguntas com o trecho esperado, separadas em
  paráfrase e literal. Experimento de HNSW com 50 mil vetores sintéticos (estruturados e
  aleatórios), `ef_search` por `set_config` com parâmetro.
- **Cap. 14, Lab 14:** manual do colaborador fictício em `aurora/documentos/manual/` (7 Markdown e
  1 HTML, públicos `todos` e `gestores`). Público padrão `gestores` quando a meta falta (falha
  fechada); filtro de perfil no `WHERE` das duas buscas; varredura iterativa `relaxed_order`;
  assinatura com texto, público e data. Três portas para "não encontrei" (limiar, sinal
  `NAO_ENCONTREI`, citação conferida). Limiares (0,01 com reranker, 0,45 sem) escolhidos com as
  mesmas 28 perguntas da avaliação: os números são otimistas e o livro diz isso.
- **Prompt novo:** `responder-com-fontes/v1`, travado em `versoes.lock`. As gravações **foram
  escritas à mão** a partir das fontes recuperadas e não são saída de modelo; uma delas não tem
  citação de propósito. Grave de novo com um modelo real.
- **Cap. 15, Lab 15:** o plano editorial previa um laboratório com GPU gratuita. Como os limites
  das GPUs gratuitas não são garantidos e este ambiente não tem GPU, o laboratório executável
  ajusta com LoRA (PEFT, `r` = 8, `query` e `value`) um classificador de chamados sobre o
  MiniLM multilíngue, na CPU, e o compara com TF-IDF, descrição das filas, embeddings congelados
  e fine-tuning completo. Chamados sintéticos de 5 filas, com frases-modelo de teste separadas das
  de treino; validação sorteada dentro do treino de propósito, para mostrar o vazamento. Três
  sementes (80,5%, 80,5% e 89,0%) porque o resultado varia. O fine-tuning completo usou uma
  configuração só (taxa 3e-5, 4 épocas), sem busca de hiperparâmetros.
- **SFT generativo:** `receitas/sft_generativo.py` (TRL `SFTTrainer`, Qwen3-0.6B, LoRA `r` = 16,
  `all-linear`) conferida com a documentação do TRL 1.20.0 e **não executada** (pede GPU). Os dois
  JSONL têm um exemplo cada, só para mostrar o formato.
- **Fatos de pgvector, embeddings da OpenAI, fine-tuning da OpenAI (em encerramento), Colab e TRL:**
  páginas oficiais consultadas em 14/12/2026.
- **Diagramas:** fontes Mermaid das figuras 13.1, 14.1, 14.2, 15.1 e 15.2 em `diagramas/`.

| Item | Situação |
| --- | --- |
| Lab 13 (12 testes, com PostgreSQL) e avaliação com MiniLM e mpnet | executado e validado |
| Lab 13, experimento HNSW (50 mil vetores) | executado e validado |
| Lab 13, embeddings por Ollama e OpenAI | revisado sem execução (sem servidor nem chave) |
| Lab 14 (15 testes, com PostgreSQL), avaliação e demonstração com gravações | executado e validado |
| Lab 14 com modelo real | revisado sem execução (sem chave de API) |
| Lab 15 (5 testes), comparação com 3 sementes e classificação com o adaptador | executado e validado, na CPU |
| Lab 15, SFT generativo com TRL | revisado sem execução (sem GPU) |

## Parte VI, primeira sessão (capítulos 16 a 18) — 15/12/2026

- **Ambiente:** Python 3.14.6, Docker, CPU, sem GPU e sem chave de API. Versões do PyPI em
  15/12/2026: pydantic-ai-slim 2.81.0, langgraph 1.3.3, langgraph-checkpoint-sqlite 3.2.0,
  fastapi 0.168.1, scikit-learn 1.10, pydantic 2.14.4. n8n 3.6.4 (imagem `n8nio/n8n:3.6.4` do
  Docker Hub; `docker.n8n.io` não resolvia no ambiente).
- **Cap. 16, Lab 16:** triagem dos chamados em código (FastAPI com HMAC, fila no SQLite com
  lease, trabalhadores, regras, TF-IDF do cap. 15 e segunda opinião por prompt) e no n8n. A
  avaliação usa o conjunto de teste sintético do cap. 15. O fluxo do n8n foi importado,
  publicado e executado de verdade no n8n 3.6.4 com 12 chamados. Ajustes do ambiente que não
  são do leitor: `N8N_LISTEN_ADDRESS=0.0.0.0` (sem IPv6 aqui) e `extra_hosts` para alcançar a API
  no host. A segunda opinião por modelo usa uma gravação escrita à mão (prompt
  `triar-chamado` v1), sem chamada real.
- **Cap. 17, Lab 17:** agente de suporte sem framework sobre `aurora_ia`. Os três chamados são
  dirigidos por roteiros escritos à mão (`roteiros.py`), não por saídas de modelo. Tokens são
  estimativas do provedor simulado. Dados de operação simulados (`dados/operacao.json`).
- **Cap. 18, Lab 18:** o mesmo agente em PydanticAI 2.81 e LangGraph 1.3, com os mesmos
  roteiros (no PydanticAI, por `FunctionModel`). O PydanticAI mostra um aviso e consulta
  `info.pydantic.dev` ao rodar; a linha de comando e os testes desligam os dois por variável de
  ambiente. A contagem de tokens do PydanticAI usa regras próprias e não é comparável à do
  provedor simulado. Os outros frameworks do capítulo foram descritos a partir das páginas
  oficiais dos pacotes (PyPI e Packagist em 15/12/2026), sem execução. O crewai 1.15.52 declara
  Python abaixo de 3.14 (o pip recusa a instalação no 3.14; conferido).
- **Diagramação:** `skill/scripts/montar.py` do kit mudou em dois pontos: a figura e a legenda
  ficam juntas numa `minipage` (a legenda da figura 16.1 caía na página seguinte) e blocos de
  código longos pedem `\needspace` de 5 linhas, para o cabeçalho não ficar sozinho no pé da
  página.
- **Diagramas:** fontes Mermaid das figuras 16.1, 16.2, 17.1 e 18.1 em `diagramas/`.

| Item | Situação |
| --- | --- |
| Lab 16 (25 testes), avaliação e caminho em código com 20 chamados | executado e validado |
| Lab 16, fluxo no n8n 3.6.4 com 12 chamados | executado e validado |
| Lab 16, segunda opinião com modelo real | revisado sem execução (sem chave de API) |
| Lab 17 (16 testes) e os três chamados com roteiros | executado e validado |
| Lab 18 (12 testes), três versões e aprovação em outro processo | executado e validado |
| Labs 17 e 18 com modelo real | revisado sem execução (sem chave de API) |
| Caps. 19 e 20 (MCP e multiagentes) | escritos na segunda sessão (abaixo) |

## Parte VI, segunda sessão (capítulos 19 e 20) — 15/12/2026

- **Ambiente:** o mesmo da primeira sessão (Python 3.14.6, CPU, sem GPU e sem chave de API).
  Versões do PyPI em 15/12/2026: mcp 2.3.0, uvicorn 0.57.0, a2a-sdk 1.4.1 (só citado).
- **Fontes consultadas em 15/12/2026:** especificação MCP 2026-07-28 (changelog, transportes e
  autorização) e o anúncio da revisão no blog do protocolo; página do SDK Python; anúncio da
  Linux Foundation sobre o A2A 1.0 (9 de abril de 2026); texto da Anthropic sobre o sistema de
  pesquisa com vários agentes (13 de junho de 2025), de onde vêm os números de 4 e 15 vezes mais
  tokens citados no cap. 20.
- **Cap. 19, Lab 19:** servidor MCP do ERP sobre as ferramentas do `cap11`, com `MCPServer`
  (o antigo FastMCP), transporte HTTP sem estado, verificação de token pelo SDK e dois escopos
  (`erp:ler` e `pedidos:solicitar`). A aprovação de pedidos continua fora do servidor. O
  `porteiro.py` recusa no HTTP (403 `insufficient_scope`) a chamada de ferramenta sem o escopo,
  lendo o cabeçalho `Mcp-Name`. O emissor de tokens é um arquivo local (`tokens.json`, com hash),
  no lugar de um servidor de autorização OAuth de verdade; o texto diz isso. O assistente do
  passo 7 usa roteiros escritos à mão. A sessão HTTP com `curl` e o cliente de teste rodaram de
  verdade e as saídas do livro vêm dessas execuções.
- **Cap. 20, Lab 20:** equipe de quatro especialistas (analista, desenvolvedor, testador e
  revisor) coordenada por código, sobre um repositório Git copiado de `src/cap20/projeto/`. Os
  commits, os testes, as recusas da oficina, o `estado.json` e o `rastro.jsonl` são reais; os
  passos dos especialistas vêm de roteiros escritos à mão (`roteiros.py`), um por demanda, papel
  e rodada. Tokens são estimativas do provedor simulado. Nada é mesclado em `main`, nenhum
  remoto é configurado e nada é enviado.
- **Diagramas:** fontes das figuras 19.1 e 20.1 em `diagramas/`.

| Item | Situação |
| --- | --- |
| Lab 19 (12 testes), sessão HTTP com 401, 403 e recursos | executado e validado |
| Lab 19, assistente com os dois tokens | executado e validado (roteiros escritos à mão) |
| Lab 19 com servidor de autorização OAuth real e modelo real | revisado sem execução |
| Lab 20 (9 testes), demandas D-42 e D-43 | executado e validado (roteiros escritos à mão) |
| Lab 20 com modelos reais | revisado sem execução (sem chave de API) |
| A2A | descrito a partir das fontes oficiais, sem execução |

## Parte VII, primeira sessão (capítulos 21 a 23) — 15/12/2026

- **Ambiente:** Python 3.14.6, CPU, sem GPU e sem chave de API. Versões do PyPI em 15/12/2026:
  openai 3.69.1, anthropic 2.21.0, opentelemetry-sdk 1.46.1; Jaeger 2.14.0 em contêiner;
  imagem `python:3.14-slim` para o contêiner isolado. Os modelos de embeddings e o reranker
  do cap. 13 foram usados a partir de cópias locais.
- **Fontes consultadas em 15/12/2026:** convenções semânticas de GenAI do OpenTelemetry;
  OWASP Top 10 for LLM Applications 2026 (3 de agosto de 2026); OWASP Top 10 for Agentic
  Applications 2026 (9 de dezembro de 2025); ficha de tramitação do PL 2.338/2023 na Câmara;
  texto da LGPD no Planalto. A situação do PL no livro é a desta data.
- **Cap. 21, Lab 21:** o extrator do cap. 10 roda sem mudanças atrás de uma pilha por empresa
  (cache exato, roteador com reserva e disjuntor, adaptadores OpenAI, Anthropic e Ollama). Os
  adaptadores rodaram de verdade contra servidores HTTP falsos (`httpx.MockTransport`) com
  respostas escritas à mão no formato de cada API. O cache semântico rodou com o embedder
  simulado e com o MiniLM do cap. 13; os números do texto vêm dessas execuções. A nova tentativa
  continua em `aurora_ia.retry`, fora dos adaptadores (que usam `max_retries=0`).
- **Cap. 22, Lab 22:** suíte de avaliação do assistente do cap. 14 sobre 28 perguntas, com
  recuperação real (embeddings e reranker locais) e respostas das versões 1 e 2 do prompt
  escritas à mão, com erros postos de propósito. O juiz é um prompt versionado
  (`juiz-fundamentacao` v1) com vereditos gravados à mão. Os rastros foram exportados de verdade
  para o Jaeger. O `montagem.py` do cap. 14 passou a fixar a versão 1 do prompt, para que a v2
  não mude o capítulo 14.
- **Cap. 23, Lab 23:** sete ataques contra o assistente de atendimento, com um "modelo" que é um
  roteiro escrito à mão e obedece a toda instrução que lê. Dados fictícios e domínios
  `.example`; nenhum e-mail sai, o laboratório só registra o que teria saído. O contêiner
  isolado rodou de verdade com Docker.
- **Diagramas:** fontes das figuras 21.1, 22.1 e 23.1 em `diagramas/`.
- **Caps. 24 e 25:** ficam para a segunda sessão da Parte VII.

| Item | Situação |
| --- | --- |
| Lab 21 (16 testes), troca de provedor, falhas, duas empresas | executado e validado (respostas escritas à mão) |
| Lab 21, cache semântico com MiniLM | executado e validado |
| Lab 21 com provedores reais | revisado sem execução (sem chave de API) |
| Lab 22 (9 testes), suíte com v1 e v2, portão, Jaeger | executado e validado (respostas e juiz escritos à mão) |
| Lab 22 com modelo real e juiz real | revisado sem execução (sem chave de API) |
| Lab 23 (22 testes), ataques, matriz, detector, contêiner | executado e validado (roteiros escritos à mão) |
| Lab 23 contra um modelo real | não feito; o roteiro é o pior caso de propósito |

## Parte VII, segunda sessão (capítulos 24 e 25) — 15/12/2026

- **Ambiente:** Python 3.14, CPU, sem GPU e sem chave de API. Docker Engine 29.10.1 e Docker
  Compose 5.8.1; PostgreSQL com pgvector (`pgvector/pgvector:pg18`) do `compose.yaml` da raiz.
- **Fontes consultadas em 15/12/2026:** páginas de preços da OpenAI e da Anthropic (cache, lote,
  busca na web, embeddings); notas de versão do Docker Engine (29.10.2, de 10/12/2026); página de
  versões do Docker Compose (5.8.0, de 17/11/2026; a 5.0 delegou o build ao Bake); documentação
  de segredos do Compose. Os preços do cap. 24 são os desta data e vencem em 90 dias no painel.
- **Cap. 24, Lab 24:** registro de consumo em PostgreSQL com custo gravado no momento da chamada
  e a data da tabela de preços. O consumo de novembro de 2026 é simulado (semente 24, 25.851
  chamadas), com um laço de 12 mil chamadas do Cerrado em 21/11. Os números do negócio
  (`dados/negocio.toml`) são fictícios. A conta de roteamento supõe os mesmos tokens em outro
  modelo e não mede qualidade. A pasta dos dados pode ser trocada por `CAP24_DADOS`, que a
  imagem do cap. 25 usa.
- **Cap. 25, Lab 25:** a imagem instala o `uv` pelo `pip`, com versão travada, porque o
  registro de onde vem a imagem oficial do `uv` estava bloqueado na rede dos testes. Em rede com
  certificado próprio, o certificado entra como segredo de build (`BUILD_OPCOES`). A
  implantação, a reversão automática, o backup e a restauração rodaram em containers reais, e os
  números do texto vêm dessas execuções.
- **CI:** o fluxo `.github/workflows/testes.yml` ganhou os labs 24 e 25 e um job com PostgreSQL
  para o painel. Foi conferido como YAML válido e os comandos rodaram localmente, mas o fluxo
  não rodou no GitHub (nada foi enviado ao repositório remoto).
- **Diagramas:** fontes das figuras 24.1 e 25.1 em `diagramas/`.
- **Tamanho:** cap. 24 com 26 páginas e cap. 25 com 26 páginas no PDF, contra 10 e 11 no plano.

| Item | Situação |
| --- | --- |
| Lab 24 (15 testes), simulação, relatórios, API do painel | executado e validado (consumo simulado) |
| Lab 24 com consumo real de provedores | não feito (sem chave de API) |
| Lab 25 (12 testes), imagem, Compose, implantação, reversão, backup | executado e validado |
| Fluxo de CI com os labs 24 e 25 | revisado sem execução no GitHub |

## Parte VIII, primeira sessão (projetos 1 a 3) — 15/12/2026

- **Ambiente:** Python 3.14, CPU, sem GPU e sem chave de API. Os três projetos rodam com o
  provedor simulado e respostas gravadas; nenhuma resposta de modelo real foi usada.
- **Divisão da Parte VIII:** esta sessão entrega os projetos 1, 2 e 3; os projetos 4, 5 e 6 ficam
  para a sessão seguinte (o `LEIA-ME-CONTINUIDADE.md` do kit diz onde retomar).
- **Projeto 1 (assistente de desenvolvimento):** o plano descrevia um assistente amplo (analisar,
  documentar, refatorar, testar, investigar defeitos, revisar diffs). O projeto foi estreitado
  para a revisão de branches com testes gerados, que roda sem ninguém conversando com ele; as
  outras tarefas ficaram nos exercícios e no desafio. O título do plano foi mantido. As respostas
  do modelo em `dados/gravacoes.yaml` foram escritas à mão para exercitar cada caminho do código;
  a avaliação (12 de 13 defeitos) mede essas respostas, não um modelo. Novo prompt
  `revisar-branch` v1; o `gerar-testes` v1 foi reaproveitado.
- **Projeto 2 (extrator de documentos):** os 30 documentos fictícios foram gerados com as funções
  do capítulo 12, e as leituras de `dados/leituras.yaml` foram escritas à mão a partir do
  gabarito, com erros de leitura plantados (cinco em documentos bons: dois que as conferências
  pegam e três que passam calados, de propósito). O acerto por campo (97,2%) mede essas leituras.
  A tela de revisão não tem autenticação e deve rodar atrás do proxy autenticado do cap. 25.
- **Projeto 3 (chatbot do manual):** as respostas reaproveitam as gravações da versão 1 do
  capítulo 22 (escritas à mão); as reescritas das perguntas de seguimento em
  `dados/condensacoes.yaml` também foram escritas à mão. Novo prompt `condensar-pergunta` v1.
  O limiar (0,20) foi calibrado com o embedder simulado e não barra nenhuma pergunta respondível;
  com ele, todas as 42 perguntas avaliadas foram ao modelo. As metas do portão
  (`dados/metas.yaml`) foram combinadas, na história do livro, com a personagem Sônia; são metas
  de exemplo. Os tokens de `dados/usuarios.yaml` são de demonstração.
- **Preços:** os custos dos três projetos usam a tabela do cap. 24 consultada em 15/12/2026.
- **CI e Makefile:** alvos `make proj-1` a `make proj-3` e as três pastas na matriz do fluxo
  `.github/workflows/testes.yml`. Os comandos rodaram localmente; o fluxo não rodou no GitHub
  (nada foi enviado ao repositório remoto).
- **Ferramentas do livro:** o `montar.py` do kit passou a reconhecer títulos "Projeto N: …"
  (abre o capítulo como PROJETO N, com P1, P2… no sumário) e o `\codinline` agora sai do modo
  vertical antes da cor, o que corrige o código que descia uma linha no início de uma célula de
  tabela. O `expandir.py` tira o prefixo `projetos/` do rótulo e o `conferir_trechos.py` procura
  também em `projetos/`.
- **Diagramas:** fontes das figuras P1.1, P2.1 e P3.1 em `diagramas/`.
- **Tamanho:** cerca de 45 páginas de corpo no PDF para os três projetos, contra 15 no plano.

| Item | Situação |
| --- | --- |
| Projeto 1 (28 testes), cinco cenários, avaliação, custo | executado e validado (respostas escritas à mão) |
| Projeto 2 (22 testes), 30 documentos, tela, webhook, avaliação, custo | executado e validado (leituras escritas à mão) |
| Projeto 3 (19 testes), índice, API, portão, lacunas, custo | executado e validado (respostas escritas à mão) |
| Os três projetos com um modelo real | não feito (sem chave de API) |
| Projetos 4 a 6 | feitos na segunda sessão (abaixo) |
| Fluxo de CI com os projetos 1 a 3 | revisado sem execução no GitHub |

## Parte VIII, segunda sessão (projetos 4 a 6) — 15/12/2026

- **Ambiente:** o mesmo da primeira sessão (Python 3.14, CPU, sem chave de API). As respostas e
  os rascunhos dos três projetos foram escritos à mão; nenhuma resposta de modelo real foi usada.
- **Projeto 4 (central de atendimento):** os 20 chamados (portal e e-mail) e os rascunhos de
  `dados/sugestoes.yaml` são fictícios e escritos à mão; dois rascunhos imitam de propósito um
  modelo ruim (o `e02`, que obedece à injeção, e o P-2009, com números calculados). A regra "nada
  vai sem atendente" está num gatilho do SQLite. Limiar do cosseno 0,20, por causa do embedder
  simulado do capítulo 13. Novo prompt `sugerir-resposta` v1.
- **Projeto 5 (assistente do ERP):** o servidor MCP do capítulo 19 e o host com as defesas do
  capítulo 23; o "modelo obediente" que executa os ataques é um roteiro escrito à mão. As duas
  linhas `http 403` da auditoria têm argumentos vazios, porque o porteiro recusa antes de ler o
  corpo; o nome da ferramenta vem do cabeçalho do cliente MCP.
- **Projeto 6 (plataforma SaaS):** a Boreal e o Cerrado são clientes fictícios com bases e
  conjuntos dourados curtos escritos para o projeto; as respostas da Aurora reaproveitam as
  gravações do capítulo 22. Novos prompts `responder-empresa` v1 e v2 (a v2 existe para o portão
  barrar). O servidor tem o seu próprio formatador de log em JSON, sem depender do `cap25`. Uma
  trava por empresa serializa as perguntas de cada empresa, porque o assistente guarda o modelo
  da vez; o registro do consumo fica fora da trava, e o estouro possível do orçamento está
  descrito no capítulo. O portão trata mudanças de latência abaixo de 100 ms como observação,
  porque o provedor gravado responde em milissegundos e oscila com a máquina. O modelo local da
  Boreal é só uma rota (`modelo-local-8b`), sem modelo de verdade.
- **Escopo do Projeto 6:** a primeira versão entregue ficou menor que o plano editorial (um
  processo, consumo em SQLite, sem fila e sem os projetos 4 e 5). A pedido de Eduardo, em
  15/12/2026, o projeto foi ampliado: consumo, chamados, rascunhos, envios e fila num PostgreSQL
  só, com segurança por linha (`ENABLE` e `FORCE ROW LEVEL SECURITY`, marca `app.empresa` por
  transação, três papéis: dono só na migração, app sem `BYPASSRLS`, painel só com leitura do
  consumo); fila no próprio PostgreSQL (`FOR UPDATE SKIP LOCKED`, prazo e desistência na
  terceira, numa função `SECURITY DEFINER` de um papel sem login); a central de atendimento do
  Projeto 4 e o assistente do ERP do Projeto 5 como serviços do plano de cada empresa; migração
  num container separado no Compose. Ficaram de fora agentes e workflows próprios da plataforma:
  o ERP segue os roteiros do Projeto 5 (sem chave de API não há modelo que escolha ferramentas).
  Novo prompt `sugerir-resposta` v2 (o v1 com o nome da empresa). Os rascunhos do atendimento da
  Boreal são escritos à mão (`dados/atendimento/boreal.yaml`); os da Aurora são os gravados no
  Projeto 4. O P4 ganhou parâmetros opcionais (`oficiais`, `dominios`) no `Sugeridor`, sem mudar
  o comportamento dele. Os testes, a avaliação e a simulação do P6 precisam do PostgreSQL da raiz
  (`DATABASE_URL`) e criam um esquema temporário por execução; no CI, o P6 saiu da matriz e roda
  no job que já tem PostgreSQL. A plataforma foi ensaiada com uma réplica; duas réplicas foram
  testadas como dois trabalhadores na mesma fila.
- **Docker:** o ensaio do Projeto 6 rodou num Docker real nesta sessão (PostgreSQL, migração,
  os três serviços pela API, portão antes do build, reversão automática e manual, consumo e
  chamados preservados no banco). Atrás do proxy do
  ambiente, o build precisa do certificado como segredo (`BUILD_OPCOES`), como no capítulo 25. Os
  segredos do ensaio são gerados por `criar-segredos.sh` e ficam fora do Git e do zip.
- **Largura dos trechos:** algumas linhas dos projetos 4 e 5 foram quebradas para caber em 66
  colunas, sem mudar o comportamento (os testes passam).
- **Capa e autoria:** a partir desta parte, o PDF usa a capa nova enviada por Eduardo, com os dois
  autores (Eduardo Andrade e Melissa Andrade), e o cabeçalho `autor` passou a ter os dois nomes.
- **Tamanho:** a Parte VIII completa tem 105 páginas no PDF, contra 15 no plano (93 antes da
  ampliação do Projeto 6).

| Item | Situação |
| --- | --- |
| Projeto 4 (17 testes), dia simulado, avaliação, custo | executado e validado (rascunhos escritos à mão) |
| Projeto 5 (24 testes), sete ataques, auditoria, custo | executado e validado (roteiro escrito à mão) |
| Projeto 6 (28 testes), isolamento na API e no PostgreSQL, fila, serviços, mês simulado, portão, custo | executado e validado (respostas e rascunhos escritos à mão) |
| Ensaio do Projeto 6 com Docker | executado e validado (containers reais) |
| Os três projetos com um modelo real | não feito (sem chave de API) |
| Fluxo de CI com os projetos 4 a 6 | revisado sem execução no GitHub |

## Parte IX (capítulo 26) — 15/12/2026

- **Ambiente:** o mesmo das partes anteriores (Python 3.14, CPU, sem chave de API). O laboratório
  26 não chama modelo nenhum: o produto é uma proposta escrita, e o código só confere a proposta e
  calcula o custo.
- **Exemplo fictício:** o Escritório Contábil Ipê, a Renata (sócia) e o Fábio (assistente) são
  fictícios, assim como a entrevista, os volumes (110 documentos por dia, 40% de NF-e) e a
  proposta. O Lucas e a Helena são os personagens da Aurora.
- **Custo:** `cap26.custo` reaproveita a tabela de preços do capítulo 24 (`precos.toml`, consultada
  em 15/12/2026) e a função `estimar_mensal`, com 10% de folga para reenvio. Os tokens por
  documento (1.050 de entrada e 85 de saída) são a média do Projeto 2 com o provedor simulado, e o
  `volumes.toml` diz isso. O conferidor reprova a proposta com preços de mais de 90 dias.
- **Conferidor:** `cap26.conferir` olha só a forma (seções, colunas das tabelas, entrega e critério
  por etapa, data dos preços, promessas absolutas). Não julga se o diagnóstico está certo, e o
  capítulo diz isso.
- **Dados de mercado:** consultados em 15/12/2026 nas fontes citadas no capítulo (Fórum Econômico
  Mundial, Future of Jobs Report 2025; Stack Overflow Developer Survey 2025, seção de IA; LinkedIn
  Empregos em Alta 2026 Brasil, pela Forbes Brasil de 8/1/2026, porque a página do LinkedIn não
  foi encontrada). Não há tabela de salários: não encontrei fonte oficial com método publicado.
- **Tamanho:** o capítulo tem cerca de 25 páginas de corpo no PDF, contra 9 no plano.

| Item | Situação |
| --- | --- |
| Laboratório 26 (8 testes), custo, conferência das propostas e do plano | executado e validado |
| Proposta com custo medido num piloto real | não feito (sem chave de API e sem cliente real) |
| Fluxo de CI com o capítulo 26 | revisado sem execução no GitHub |

## Fechamento da edição 1.0 (15/12/2026)

- **Consolidação:** livro único com Apresentação, Partes I a IX, Apêndices A a F e "Sobre os autores"; 721 páginas no formato 16 x 24 cm, acima das cerca de 400 previstas, por decisão de priorizar a qualidade.
- **Testes:** 486 passando em ambiente novo (481 sem PostgreSQL e 5 a mais com ele). Não executados fora do CI: os 3 testes que exigem Docker (1 no cap. 23, 2 no cap. 25), o `ensaio.sh` do Projeto 6, o job Laravel e o n8n.
- **Etiquetas:** o que depende de chave paga, modelo local ou GPU continua `revisado`. A lista de execuções para trocar a etiqueta está em `docs/CHECKLIST-MELISSA.md`.
- **Datas:** os quadros "Consultado em" (14 e 15/12/2026) estão listados na planilha de fatos datáveis, base da atualização semestral.
- **Modelos reutilizáveis:** `modelos/` ganhou prompt, arquitetura, operação e checklists (Apêndice D).
