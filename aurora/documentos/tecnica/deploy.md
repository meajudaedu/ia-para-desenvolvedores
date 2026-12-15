# Deploy e rollback

## Caminho de uma mudança
Toda mudança entra por pull request, com os testes do CI verdes e pelo menos uma revisão aprovada. Depois do merge na branch principal, a versão vai sozinha para homologação. Produção só recebe versões que passaram por homologação.

## Janela de deploy
Deploy em produção acontece às terças e quintas, a partir das 19h, com alguém da equipe de plantão acompanhando. Sexta-feira, véspera de feriado e os três últimos dias úteis do mês, quando o faturamento é maior, não têm deploy, salvo correção de incidente aprovada pelo líder técnico.

## Rollback
Se a versão nova aumentar a taxa de erros ou a latência nos primeiros 30 minutos, volte para a versão anterior com `make rollback` no repositório de infraestrutura. A volta de versão não desfaz migrações; por isso elas precisam ser compatíveis com o código anterior. Avise no canal de incidentes e abra o registro.

## Feature flags
Funcionalidade grande entra desligada, atrás de uma flag, e é ligada primeiro para os funcionários e depois para um grupo de clientes. Flag que ficou ligada para todos por mais de 30 dias deve ser removida do código.
