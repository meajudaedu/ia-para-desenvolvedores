# Acesso e segredos

## Contas e autenticação
Todo acesso a sistemas internos usa a conta corporativa com autenticação em dois fatores. Contas compartilhadas são proibidas. Quando alguém sai da empresa, o RH avisa a TI no mesmo dia e todos os acessos são revogados.

## Cofre de segredos
Senhas de banco, tokens de serviço, chaves de API de provedores e certificados ficam no cofre de segredos. Nada disso vai para o repositório, para arquivos de configuração versionados ou para mensagens de chat. O `.env` local só tem chaves de teste com limite de gasto baixo.

## Rotação
Tokens de serviço e chaves de provedores de IA são trocados a cada 90 dias, ou na hora, se houver suspeita de vazamento. A chave antiga é revogada depois que todos os serviços passam a usar a nova.

## Acesso a produção
Ninguém tem acesso permanente ao banco de produção. O acesso é pedido pelo sistema de chamados, com o motivo, aprovado pelo líder técnico e liberado por no máximo 4 horas. Todo comando executado fica registrado.
