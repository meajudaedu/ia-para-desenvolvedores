# Soluções dos exercícios

### Capítulo 12
1. Porque cada página vira texto e também imagem, e as duas coisas contam tokens. Num PDF escaneado, cada página é uma imagem inteira. Cem páginas podem custar mais que a pergunta que você queria fazer sobre elas.
2. O OCR erra de forma visível: deixa campo vazio, troca caractere por símbolo estranho, quebra a linha no lugar errado. O modelo multimodal erra de forma plausível: devolve um número bem formado, com o formato certo, que não está no documento. Por isso a revisão não pode confiar na aparência da leitura: a conferência precisa recalcular dígitos e cruzar campos.
3. A chave lida trocou um 7 por um 1. O código recalculou o dígito verificador das 43 primeiras posições por módulo 11, e ele não bateu com o 44º, então o documento foi para a revisão. Com legibilidade boa, a chave sozinha teria segurado o documento.
4. Muda o valor de cada posição: as doze primeiras podem ter letras maiúsculas, e cada caractere vale o seu código ASCII menos 48 ("0" vale 0, "A" vale 17). Continuam iguais o cálculo por módulo 11, os pesos e os dois dígitos verificadores numéricos no fim; os CNPJs numéricos existentes continuam válidos.
5. Porque o fator de vencimento chegou a 9999 em 21 de fevereiro de 2025 e voltou para 1000 no dia seguinte. O mesmo fator corresponde a duas datas, separadas por 25 anos, e o validador fica com a mais próxima de hoje.
6. Porque um comprovante é uma imagem que qualquer pessoa edita, e campos certos não provam que o dinheiro entrou. O título só é baixado quando o crédito aparece no extrato do banco.
Desafio: resposta aberta; espera-se a leitura do XML com a biblioteca padrão (sem modelo), a chave e o CNPJ do emitente conferidos com as funções do laboratório, a comparação do valor total do XML com o lido do PDF da mesma chave, a ida para revisão quando divergirem e testes com um XML sintético, com e sem o PDF correspondente.
