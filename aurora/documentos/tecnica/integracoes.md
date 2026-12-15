# Integrações externas

## Nota fiscal eletrônica
A emissão da NF-e é feita por um serviço próprio, que assina o XML com o certificado digital da empresa e o transmite à SEFAZ. Se a SEFAZ não responder, o serviço entra em contingência, emite com o tipo de emissão de contingência e transmite depois. O XML autorizado fica guardado por 5 anos e é enviado ao cliente por e-mail e pelo portal.

## Bancos e boletos
Os boletos são registrados pela API do banco no momento do faturamento. O retorno de pagamentos chega duas vezes por dia; o job de baixa marca os títulos como pagos. Pix recebido é conciliado pelo extrato, nunca pelo comprovante enviado pelo cliente (capítulo 12).

## Transportadoras
As transportadoras avisam mudanças de situação da entrega por webhook. O webhook é assinado com uma chave por transportadora, e a assinatura é conferida antes de qualquer gravação. Eventos repetidos são ignorados pelo identificador do evento.

## Pedidos vindos do ERP do cliente
Alguns clientes grandes mandam pedidos pelo sistema deles, num arquivo CSV com leiaute fixo, deixado numa pasta SFTP. Um job importa os arquivos a cada 15 minutos, valida os itens com as mesmas regras da API e manda os inválidos para a fila de revisão do comercial.
