# Checklist de segurança de uma aplicação com modelo

O modelo não é a barreira de segurança. Cada item abaixo vale
mesmo quando a injeção de prompt funciona.

Dados
- [ ] Segredos e chaves fora do contexto do modelo; resposta e logs com segredo redigido.
- [ ] Só os campos que a tarefa pede vão ao modelo (minimização).
- [ ] Dado pessoal fora de logs, de embeddings e de dados de treino, ou com base legal.
- [ ] Retenção e uso do provedor conferidos no contrato.

Entrada
- [ ] Todo texto de fora (e-mail, documento, página, chamado) tratado como dado, nunca como instrução.
- [ ] Só documentos de origem aprovada entram no índice.
- [ ] Descrição de ferramenta de terceiro fixada por hash e revisada a cada mudança.

Ação
- [ ] Ferramentas por papel, com o mínimo necessário.
- [ ] Ação que sai da empresa (e-mail, pagamento, exclusão) pede uma pessoa.
- [ ] Código gerado ou sugerido roda em contêiner sem rede e sem segredos.

Saída
- [ ] Resposta validada: formato, contatos e links que a empresa publica.
- [ ] Renderização segura (sem imagem ou link montado pelo modelo).

Operação
- [ ] Limite de taxa e de gasto por empresa e por usuário.
- [ ] Auditoria com quem, quando, o quê, com hash do conteúdo.
- [ ] Teste dos ataques conhecidos a cada troca de prompt, de modelo ou de ferramenta.
