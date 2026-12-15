# Arquitetura dos sistemas

## Visão geral
O ERP legado, escrito em PHP, guarda clientes, produtos, estoque, pedidos e títulos. O portal do cliente é a aplicação web onde os clientes fazem pedidos e baixam notas. A API interna de pedidos fica entre os dois: o portal nunca grava direto no banco do ERP. A API de IA (capítulo 9) é um serviço separado, que fala com os provedores de modelos em nome do portal e dos sistemas internos.

## Ambientes
Existem três ambientes: desenvolvimento, na máquina de cada pessoa; homologação, que recebe cada branch aprovada e usa uma cópia do banco com dados mascarados; e produção. Dado real de cliente nunca vai para desenvolvimento nem para homologação.

## Onde cada serviço roda
Produção roda em containers numa nuvem pública, região São Paulo. O banco principal é um PostgreSQL gerenciado, com uma réplica de leitura para relatórios. O ERP legado ainda roda numa máquina virtual própria, que será migrada para containers.

## Comunicação entre serviços
Serviços conversam por HTTP com token de serviço, sempre pela rede interna. Trabalho demorado, como faturamento e envio de e-mails, vai para a fila de jobs e é processado em segundo plano. Nenhum serviço lê a tabela de outro: quem precisa de um dado chama a API do dono.
