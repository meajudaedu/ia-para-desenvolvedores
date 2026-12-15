"""As alternativas antes do fine-tuning.

1. TF-IDF + regressão logística (o caminho do capítulo 2).
2. Descrição de cada fila + similaridade de embeddings, sem
   treino nenhum (o equivalente a "explicar no prompt").
3. Embeddings congelados + regressão logística.
"""
import numpy as np
import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from transformers import AutoModel, AutoTokenizer

DESCRICOES = {
    "comercial": "preço, tabela de preços, desconto, proposta, "
                 "campanha, comissão e meta de vendas",
    "financeiro": "crédito do cliente, boleto, título, cobrança, "
                  "pagamento e Pix",
    "fiscal": "nota fiscal eletrônica, XML, SEFAZ, impostos e "
              "carta de correção",
    "logistica": "estoque, depósito, separação, transporte, "
                 "entrega e coleta",
    "sistema": "erro no portal, tela, lentidão, integração, API "
               "e processamento",
}


def tfidf(treino, teste) -> np.ndarray:
    vetorizador = TfidfVectorizer(ngram_range=(1, 2),
                                  sublinear_tf=True)
    x = vetorizador.fit_transform(treino[0])
    modelo = LogisticRegression(max_iter=2000, C=10)
    modelo.fit(x, treino[1])
    return modelo.predict(vetorizador.transform(teste[0]))


class Codificador:
    """Média dos vetores dos tokens (mean pooling), normalizada."""

    def __init__(self, caminho: str) -> None:
        self.tok = AutoTokenizer.from_pretrained(caminho)
        self.modelo = AutoModel.from_pretrained(caminho).eval()

    @torch.no_grad()
    def __call__(self, textos: list[str]) -> np.ndarray:
        saidas = []
        for i in range(0, len(textos), 64):
            lote = self.tok(textos[i:i + 64], padding=True,
                            truncation=True, max_length=64,
                            return_tensors="pt")
            h = self.modelo(**lote).last_hidden_state
            m = lote["attention_mask"].unsqueeze(-1)
            media = (h * m).sum(1) / m.sum(1)
            saidas.append(torch.nn.functional.normalize(media))
        return torch.cat(saidas).numpy()


def por_descricao(cod: Codificador, filas, teste) -> np.ndarray:
    alvos = cod([DESCRICOES[f] for f in filas])
    return (cod(teste[0]) @ alvos.T).argmax(axis=1)


def embeddings_congelados(cod: Codificador, treino,
                          teste) -> np.ndarray:
    modelo = LogisticRegression(max_iter=2000, C=10)
    modelo.fit(cod(treino[0]), treino[1])
    return modelo.predict(cod(teste[0]))
