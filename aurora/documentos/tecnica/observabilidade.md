# Logs, métricas e alertas

## Logs
Os serviços escrevem logs em JSON, uma linha por evento, com `request_id`, serviço, nível e código do evento. Dado pessoal não entra em log: nada de nome, CNPJ, e-mail, telefone ou valor de pedido. Logs ficam 30 dias na ferramenta de busca e 1 ano no armazenamento frio.

## Correlação de requisições
O portal cria um `X-Request-Id` para cada requisição e todos os serviços repassam o mesmo valor. Para seguir um problema de ponta a ponta, busque esse identificador nos logs de todos os serviços.

## Métricas
Cada serviço expõe taxa de requisições, taxa de erros e latência (percentis 50, 95 e 99). A API de IA expõe também tokens e custo por empresa, calculados como no capítulo 9.

## Alertas
Alerta só existe se alguém precisa agir quando ele toca. Os alertas de produção são: taxa de erros acima de 2% por 5 minutos, latência do percentil 95 acima de 2 segundos por 10 minutos, fila de jobs com mais de 500 itens parados e orçamento diário de IA acima de 80%. Todo alerta tem um link para o procedimento de resposta.
