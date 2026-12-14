# Regras do projeto

## Fontes de verdade
As regras de negócio valem como estão nos documentos desta pasta e no código de produção. Quando um documento e o código discordarem, diga que há divergência, cite os dois e não escolha um lado; quem decide é a gerência da área.

## Como responder
Cite o documento e a seção de onde tirou cada regra, no formato `arquivo#seção`. Se a resposta não estiver nos documentos fornecidos, diga que não encontrou e sugira a quem perguntar. Não invente percentuais, prazos nem valores.

## Código
Siga `padroes-de-codigo.md`. Dinheiro sempre em Decimal com ROUND_HALF_UP; SQL sempre parametrizado; nenhum dado de cliente em log.

## Dados de clientes
Não repita CNPJ, telefone ou e-mail de clientes nas respostas, mesmo que apareçam no contexto.
