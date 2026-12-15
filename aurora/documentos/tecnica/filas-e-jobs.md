# Filas e jobs

## Para que serve a fila
Tudo o que demora mais que alguns segundos, ou depende de um sistema externo, vira um job na fila: faturamento, envio de e-mail, registro de boleto, importação de arquivos e chamadas longas à API de IA. A requisição do usuário só grava o job e responde.

## Idempotência
Todo job pode rodar mais de uma vez, porque um trabalhador pode cair no meio. Por isso cada job tem uma chave de idempotência e confere, antes de agir, se aquele trabalho já foi feito. Um job de faturamento que roda duas vezes não pode emitir duas notas.

## Tentativas e fila de mortos
Um job que falha é tentado de novo até 5 vezes, com espera exponencial. Depois da quinta falha, vai para a fila de mortos (dead letter) e gera um alerta. Nada é apagado da fila de mortos sem que alguém entenda a falha.

## Reprocessar
Para reprocessar, corrija a causa e rode `make reprocessar FILA=<nome>` no repositório de infraestrutura. O comando devolve os jobs da fila de mortos para a fila normal, e a idempotência garante que o que já tinha sido feito não se repete.
