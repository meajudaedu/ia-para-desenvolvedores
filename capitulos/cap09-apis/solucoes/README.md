# Soluções dos exercícios

### Capítulo 9
1. Tudo o que o navegador baixa pode ser lido por quem abre a página: minificar só deixa o código mais difícil de ler, e a chave continua no arquivo. A chave do provedor fica no servidor, e o navegador fala com a sua API.
2. A chave do provedor autentica a sua empresa junto ao provedor e paga as chamadas. A chave da aplicação autentica os clientes da sua API e diz qual empresa e qual usuário fez cada pergunta. Ela é guardada só como hash para que um vazamento do arquivo de chaves não permita chamar a API.
3. Valem repetir os erros transitórios: 429 por excesso momentâneo de chamadas, 500 e 529. Os erros 400 e 401 se repetem iguais. O 429 não vale repetir quando indica crédito esgotado ou limite de gasto atingido (na OpenAI, o código `insufficient_quota`).
4. Para que os clientes que falharam juntos não voltem todos no mesmo instante e sobrecarreguem o provedor de novo. O sorteio espalha as novas tentativas dentro do intervalo.
5. Porque o status HTTP sai no primeiro byte. Buscando o primeiro pedaço numa dependência, que roda antes de a resposta começar, a API ainda pode repetir a chamada ou devolver 503. Dentro da rota, a resposta já teria começado com 200.
6. Até nove: cada uma das três tentativas do `com_retry` vira até três chamadas do SDK (a primeira e duas repetições). Por isso o repositório desliga a repetição do SDK e fica com três.
Desafio: resposta aberta; espera-se uma janela por chave (contador por minuto ou balde de fichas) com o relógio passado como parâmetro, o 429 com `Retry-After` em segundos, testes que avançam o relógio sem dormir e um cliente Node que espera o tempo indicado antes de tentar de novo.
