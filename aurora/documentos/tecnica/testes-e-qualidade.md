# Testes e qualidade

## O que testar
Regras de negócio têm testes de unidade com as fronteiras das faixas. Rotas da API têm testes de contrato, que conferem status, corpo e códigos de erro. Integrações externas são testadas com respostas gravadas, nunca chamando o sistema real no CI.

## Revisão de código
Todo pull request tem pelo menos uma revisão de outra pessoa. Quem revisa roda o código quando a mudança mexe em dinheiro, estoque ou permissões. Código gerado por assistente de IA passa pela mesma revisão, sem exceção, e o autor do pull request responde por ele.

## Dados de teste
Testes usam só dados fictícios. É proibido copiar dados de produção para fixtures, mesmo mascarados à mão.

## Quando o CI falha
CI vermelho na branch principal é prioridade da equipe: ninguém faz merge até ele voltar a ficar verde. Teste instável não é desligado; é marcado, investigado e corrigido na mesma semana.
