"""Compara as alternativas no conjunto de teste.

uv run python -m cap15.gerar_dados
uv run python -m cap15.comparar [--completo] [--erros]
"""
import argparse
import os
from pathlib import Path

from sklearn.metrics import accuracy_score, f1_score

from . import bases, lora
from .dados import FILAS, carregar, separar

MODELO = os.environ.get(
    "AURORA_MODELO_BASE",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
SAIDA = Path(__file__).resolve().parents[2] / "saida"


def linha(nome, real, previsto, extra=""):
    acc = accuracy_score(real, previsto)
    f1 = f1_score(real, previsto, average="macro")
    print(f"{nome:28} {acc:6.1%} {f1:6.3f}  {extra}")


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--completo", action="store_true",
                      help="também treina o modelo inteiro")
    args.add_argument("--erros", action="store_true")
    args.add_argument("--epocas", type=int, default=4)
    args.add_argument("--sementes", default="15",
                      help="sementes do LoRA, separadas por vírgula")
    opcoes = args.parse_args()
    todos = carregar("treino")
    treino, validacao = separar(*todos)
    teste = carregar("teste")
    print(f"treino {len(treino[0])}, validação "
          f"{len(validacao[0])}, teste {len(teste[0])}")
    cod = bases.Codificador(MODELO)
    previsoes = {
        "TF-IDF + regressão": bases.tfidf(treino, teste),
        "descrição das filas": bases.por_descricao(cod, FILAS,
                                                   teste),
        "embeddings congelados": bases.embeddings_congelados(
            cod, treino, teste),
    }
    sementes = [int(s) for s in opcoes.sementes.split(",")]
    variantes = [(("LoRA r=8" if s == sementes[0]
                   else f"LoRA r=8, semente {s}"), True, s)
                 for s in sementes]
    if opcoes.completo:
        variantes.append(("fine-tuning completo", False, 15))
    extras = {}
    for nome, usa_lora, semente in variantes:
        print(f"treinando: {nome}")
        t = lora.treinar(MODELO, len(FILAS), treino, validacao,
                         lora=usa_lora, epocas=opcoes.epocas,
                         semente=semente)
        previsoes[nome] = lora.prever(t.modelo, t.tok, teste[0])
        extras[nome] = (f"{t.treinaveis:,} de {t.total:,} "
                        f"parâmetros, {t.segundos:.0f} s")
        if usa_lora and semente == sementes[0]:
            destino = SAIDA / "adaptador"
            t.modelo.save_pretrained(destino)
            mb = sum(a.stat().st_size for a in destino.iterdir())
            extras[nome] += f", adaptador {mb / 1e6:.1f} MB"
    print(f"\n{'método':28} {'acerto':>6} {'F1':>6}")
    for nome, previsto in previsoes.items():
        linha(nome, teste[1], previsto, extras.get(nome, ""))
    if opcoes.erros:
        for nome in ("embeddings congelados", "LoRA r=8"):
            print(f"\nerros de {nome}:")
            for texto, real, prev in zip(teste[0], teste[1],
                                         previsoes[nome]):
                if real != prev:
                    print(f"  {FILAS[real]:>10} -> "
                          f"{FILAS[prev]:<10} {texto}")


if __name__ == "__main__":
    main()
