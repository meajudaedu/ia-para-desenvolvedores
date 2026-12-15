# Banco de dados

## Migrações
Toda mudança de esquema é uma migração numerada em `aurora/dados`. Migração aplicada em produção não se edita: para corrigir, escreva a próxima. Migrações rodam antes do deploy da aplicação e precisam ser compatíveis com a versão anterior do código, porque as duas convivem durante a troca.

## Backup e restauração
O backup completo roda todo dia às 2h e fica guardado por 30 dias, em outra região. O banco gerenciado também guarda os logs de transação, o que permite voltar a qualquer minuto dos últimos 7 dias. Todo mês, alguém da equipe restaura o backup num banco separado e confere se a aplicação sobe com ele. Backup que nunca foi restaurado não conta como backup.

## Réplica de leitura
Relatórios pesados, painéis e exportações leem da réplica, nunca do banco principal. A réplica pode ficar alguns segundos atrás; telas que mostram o pedido logo depois de gravá-lo leem do principal.

## Conexões
Cada serviço usa um pool com no máximo 20 conexões. Consulta que passa de 5 segundos é cancelada pelo próprio banco (`statement_timeout`). Se uma tela precisa de mais que isso, o problema é a consulta ou o índice, não o limite.

## Índices
Antes de criar um índice, rode a consulta com `EXPLAIN ANALYZE` e guarde o plano no pull request. Índice em tabela grande é criado com `CREATE INDEX CONCURRENTLY`, fora do horário comercial, numa migração separada.
