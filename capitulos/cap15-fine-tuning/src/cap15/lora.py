"""Fine-tuning do classificador: com LoRA ou completo.

Uma cabeça de classificação nova vai em cima do mesmo modelo de
embeddings. Com LoRA, só as matrizes pequenas e a cabeça treinam.
"""
import time
from dataclasses import dataclass

import torch
from peft import LoraConfig, TaskType, get_peft_model
from transformers import (AutoModelForSequenceClassification,
                          AutoTokenizer)


@dataclass
class Treino:
    modelo: torch.nn.Module
    tok: object
    treinaveis: int
    total: int
    segundos: float


def preparar(caminho: str, n_filas: int, lora: bool, r: int = 8,
             semente: int = 15):
    torch.manual_seed(semente)
    tok = AutoTokenizer.from_pretrained(caminho)
    modelo = AutoModelForSequenceClassification.from_pretrained(
        caminho, num_labels=n_filas)
    if lora:
        config = LoraConfig(task_type=TaskType.SEQ_CLS, r=r,
                            lora_alpha=2 * r, lora_dropout=0.1,
                            target_modules=["query", "value"])
        modelo = get_peft_model(modelo, config)
    return modelo, tok


def contar(modelo) -> tuple[int, int]:
    treinaveis = sum(p.numel() for p in modelo.parameters()
                     if p.requires_grad)
    total = sum(p.numel() for p in modelo.parameters())
    return treinaveis, total


@torch.no_grad()
def prever(modelo, tok, textos: list[str]) -> list[int]:
    modelo.eval()
    saida = []
    for i in range(0, len(textos), 64):
        lote = tok(textos[i:i + 64], padding=True, truncation=True,
                   max_length=64, return_tensors="pt")
        saida += modelo(**lote).logits.argmax(-1).tolist()
    return saida


def treinar(caminho: str, n_filas: int, treino, validacao,
            lora: bool = True, epocas: int = 4,
            taxa: float | None = None, lote: int = 16,
            semente: int = 15) -> Treino:
    modelo, tok = preparar(caminho, n_filas, lora,
                           semente=semente)
    taxa = taxa or (1e-3 if lora else 3e-5)
    otimizador = torch.optim.AdamW(
        [p for p in modelo.parameters() if p.requires_grad],
        lr=taxa)
    gerador = torch.Generator().manual_seed(semente)
    inicio = time.perf_counter()
    for epoca in range(1, epocas + 1):
        modelo.train()
        ordem = torch.randperm(len(treino[0]), generator=gerador)
        soma = 0.0
        for i in range(0, len(ordem), lote):
            idx = ordem[i:i + lote].tolist()
            entrada = tok([treino[0][j] for j in idx], padding=True,
                          truncation=True, max_length=64,
                          return_tensors="pt")
            rotulos = torch.tensor([treino[1][j] for j in idx])
            perda = modelo(**entrada, labels=rotulos).loss
            perda.backward()
            otimizador.step()
            otimizador.zero_grad()
            soma += perda.item() * len(idx)
        acertos = sum(a == b for a, b in zip(
            prever(modelo, tok, validacao[0]), validacao[1]))
        print(f"  época {epoca}: perda {soma / len(ordem):.3f}  "
              f"validação {acertos / len(validacao[1]):.2%}")
    segundos = time.perf_counter() - inicio
    return Treino(modelo, tok, *contar(modelo), segundos)
