# Soluções dos exercícios

### Capítulo 7
1. Com o motivo (um programa lê a resposta e põe o chamado na fila), o modelo entende o que conta como erro: ponto final, explicação, acento. Só a exigência deixa esses casos por conta do modelo.
2. Quando o formato é difícil de descrever em palavras ou quando há casos ambíguos que a regra sozinha não resolve, como o chamado com dois assuntos. Antes, tente melhorar a instrução.
3. Com `str.format`, as chaves dos JSONs de exemplo seriam lidas como variáveis. O cuidado é o cifrão: um valor literal como "R$ 25,00" precisa ser escrito `$$` no texto do prompt, e a biblioteca recusa o cifrão solto.
4. Impede que uma versão publicada seja editada sem que ninguém perceba e que uma versão nova entre sem ser registrada. Não impede um prompt ruim: uma versão nova travada e mal escrita passa pela trava; quem pega isso é a regressão.
5. Para saber para qual texto as respostas valem. Se o prompt mudou, a gravação antiga não diz nada sobre ele, e o executor recusa até que se grave de novo.
6. Exemplo: "Aponte até cinco problemas deste módulo, em ordem de gravidade. Para cada um, dê a linha, o problema numa frase e o que conferir para confirmar. Se não houver problema, responda que não encontrou."
Desafio: resposta aberta; espera-se `planejar-tarefa/v2.yaml` com o campo `risco` no formato pedido e no exemplo, um caso em `casos.yaml` com verificação de JSON e de `risco` em cada passo, a versão incluída com `cap07.trava --incluir`, gravações feitas com `--gravar` e uma comparação das falhas e dos tokens de v1 e v2.
