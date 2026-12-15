# Proposta: triagem e leitura de documentos no Escritório Contábil Ipê

Preparada por Lucas para Renata (sócia), a partir do diagnóstico
em `entrevista.md`. O escritório e todos os números são fictícios.

## Diagnóstico

O escritório recebe cerca de 110 documentos por dia útil, por
e-mail e por WhatsApp, espalhados nas caixas de sete pessoas. Os
assistentes baixam, renomeiam, separam por cliente e digitam
data, valor e CNPJ numa planilha que vira arquivo de importação
do sistema contábil. O tempo gasto ainda não foi medido; o relato
é de "metade da manhã" por assistente. Uns 40% dos documentos são
NF-e de compra, que existem também em XML.

## Problema escolhido

Reduzir o tempo entre o documento chegar e os dados dele estarem
prontos para importar, sem perder documento e sem lançar dado
errado. As perguntas dos clientes pelo WhatsApp ficam para depois
(veja "Fora do escopo").

## Alternativas sem IA

- NF-e: importar o XML baixado com o certificado digital do
  cliente. O dado já vem estruturado; ler o PDF com um modelo
  seria mais caro e menos confiável.
- Caixa de entrada única: um endereço de e-mail só para
  documentos, com regras por remetente para separar por cliente.
  Resolve boa parte do "documento perdido" sem nenhum modelo.
- Vencimento de guias: o sistema contábil já gera a lista; um
  envio automático por e-mail na semana do vencimento resolve as
  perguntas mais comuns.

## Solução proposta

Para o que sobra (boletos, recibos, comprovantes, extratos, notas
de serviço em PDF e fotos), a leitura com modelo do Projeto 2 do
livro: triagem do tipo de documento, extração dos campos com
esquema validado, conferência dos dígitos do código de barras,
deduplicação e uma tela de revisão em que o assistente confirma
ou corrige cada documento antes da exportação. Nada é lançado no
sistema contábil sem a revisão de uma pessoa.

## Arquitetura

Caixa de e-mail dedicada, lida a cada cinco minutos; XML de NF-e
vai direto para o arquivo de importação; os demais anexos passam
pela triagem e pela extração (modelo na nuvem, sem ferramentas e
sem acesso a outros sistemas), ficam na fila de revisão e, depois
de confirmados, saem no leiaute de importação do sistema
contábil. Um servidor pequeno na nuvem ou o próprio servidor do
escritório, com o Compose do capítulo 25 e backup diário.

## Custo

Custo do modelo por mês, com 66 documentos por dia útil, 22 dias
e 10% de folga para reenvio, a partir da média de tokens medida
no Projeto 2 (consultado em 15/12/2026, páginas oficiais de
preços da Anthropic e da OpenAI):

| Modelo | Custo por mês |
| --- | --- |
| claude-sonnet-5-5 | US$ 4,71 |
| gpt-6.2-sol | US$ 4,71 |
| claude-haiku-5-5 | US$ 0,24 |
| gpt-6-luna | US$ 0,24 |

A escolha entre o modelo maior e o menor sai do piloto: os dois
rodam no mesmo conjunto de 300 documentos com gabarito, e fica o
mais barato que atingir o critério de acerto. A conversão para
reais usa a cotação do dia da assinatura.

Implantação: 120 horas de trabalho, em três etapas. Operação:
até 6 horas por mês de acompanhamento e ajustes, mais o servidor,
cotado na assinatura com o provedor escolhido pelo escritório.

## Riscos

| Risco | Impacto | Mitigação | Responsável |
| --- | --- | --- | --- |
| Valor ou data lidos errado | Guia ou lançamento errado | Revisão obrigatória; dígitos do código de barras conferidos | Lucas |
| Dados de clientes no provedor | Exposição e LGPD | Contrato de operador, retenção mínima no provedor, sem dados de folha na fase 1 | Renata |
| Texto malicioso num documento | Instrução lida como ordem | Modelo sem ferramentas; saída só no esquema | Lucas |
| Equipe não adota | Processo antigo continua | Piloto com dois assistentes que ajudam a desenhar a tela | Renata |
| Dependência de uma pessoa | Ninguém mantém | Documento de operação e treinamento de uma segunda pessoa | Lucas |
| Custo acima do previsto | Margem menor | Orçamento mensal com alerta e troca de modelo (capítulo 24) | Lucas |

## Indicadores

| Indicador | Linha de base | Meta | Como medir |
| --- | --- | --- | --- |
| Tempo do documento recebido ao pronto para importar | medir nos dias 1 a 15 | metade da linha de base | registro de horário na fila |
| Campos corrigidos na revisão | não existe hoje | até 5% dos campos | contagem na tela de revisão |
| Documento lançado sem revisão | não se aplica | nenhum | trava no banco e auditoria |
| Documento perdido no fechamento | 1 a 2 por mês (relato) | nenhum | lista de pendências por cliente |
| Custo do modelo | não existe hoje | até US$ 15 por mês | painel de custos |

## Plano de 30, 60 e 90 dias

### Dias 1 a 30

Medir a linha de base, montar a caixa única e a importação do
XML, e rodar o piloto em paralelo com o processo atual, com dez
clientes e dois assistentes.

**Entrega:** caixa única no ar, XML importado, 300 documentos do
piloto lidos e conferidos contra o gabarito feito pelos
assistentes.

**Critério:** linha de base medida; pelo menos 95% dos campos
certos no piloto com o modelo escolhido; nenhuma exportação sem
revisão.

### Dias 31 a 60

Levar a leitura para todos os clientes, com a tela de revisão e
o arquivo de importação, e desligar a digitação manual.

**Entrega:** fluxo completo em produção, documento de operação e
uma segunda pessoa treinada.

**Critério:** sete assistentes usando a tela; campos corrigidos
até 8%; custo dentro do orçamento.

### Dias 61 a 90

Medir, ajustar o que a revisão mostrou e decidir a segunda fase.

**Entrega:** relatório com os indicadores contra a linha de base
e proposta (ou não) da segunda fase.

**Critério:** tempo até o pronto para importar na metade da linha
de base ou explicação escrita do porquê; decisão da Renata
registrada.

## Fora do escopo

- Lançamento automático no sistema contábil.
- Respostas automáticas aos clientes pelo WhatsApp. Pode entrar
  numa segunda fase, como rascunho que um assistente aprova
  (Projeto 4), depois de 90 dias de dados.
- Integração com a API do WhatsApp; na primeira fase, os
  documentos do WhatsApp são encaminhados para a caixa única.
- Documentos da folha de pagamento.
- Apuração de impostos e qualquer decisão fiscal.

## Critérios de aceite

- Os indicadores da tabela acima medidos e entregues no dia 90.
- Testes automatizados da leitura passando no conjunto do piloto.
- Backup restaurado num banco separado pelo menos uma vez.
- Documento de operação seguido por uma pessoa do escritório sem
  ajuda.
