# Arquitetura: <sistema>

Versão <n>, <data>. Responsável: <nome>.

## Problema e decisão de usar (ou não) um modelo

O problema em uma frase, o que se tentou sem modelo e por que não
bastou. Se uma regra, um relatório ou uma integração resolve, pare
aqui.

## Diagrama

Entrada, processamento, onde o modelo é chamado, onde as pessoas
revisam, saída e onde cada coisa roda. Uma figura, cinco caixas.

## O que o modelo faz e o que ele não faz

- Faz: <ler, classificar, redigir, ...>
- Não faz: <decidir destino, aprovar, gravar no sistema, ...>
- Quem decide: <código, regra ou pessoa>

## Dados

| Dado | Origem | Sensível? | Vai ao provedor? | Retenção |
| --- | --- | --- | --- | --- |
| <dado> | <sistema> | sim ou não | sim ou não | <prazo> |

## Contratos

Entradas e saídas validadas (esquemas), erros esperados e o que
cada um provoca (repetir, revisar, descartar).

## Modelos e prompts

| Tarefa | Modelo e versão fixada | Prompt e versão |
| --- | --- | --- |
| <tarefa> | <modelo> | <nome> v<n> |

## Avaliação

Conjunto, métricas, meta, data da última medição e o portão que
barra a troca de prompt ou de modelo.

## Custo

Tokens por chamada, volume, preço (com a data da consulta) e o
orçamento mensal com alerta.

## Falhas e reversão

O que acontece quando o provedor cai, quando o modelo erra, quando
o orçamento acaba e como se volta à versão anterior.

## Segurança e privacidade

Resumo do checklist de segurança, base legal e contrato com o
provedor.
