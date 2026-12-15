"""Classifica um chamado com o adaptador LoRA salvo.

uv run python -m cap15.classificar "texto do chamado"
"""
import sys

import torch
from peft import PeftModel
from transformers import (AutoModelForSequenceClassification,
                          AutoTokenizer)

from .comparar import MODELO, SAIDA
from .dados import FILAS


def main() -> None:
    tok = AutoTokenizer.from_pretrained(MODELO)
    base = AutoModelForSequenceClassification.from_pretrained(
        MODELO, num_labels=len(FILAS))
    modelo = PeftModel.from_pretrained(base, SAIDA / "adaptador")
    modelo.eval()
    for texto in sys.argv[1:]:
        with torch.no_grad():
            logits = modelo(**tok(texto, return_tensors="pt")).logits
        prob = logits.softmax(-1)[0]
        i = int(prob.argmax())
        print(f"{FILAS[i]:10} {prob[i]:.2f}  {texto}")


if __name__ == "__main__":
    main()
