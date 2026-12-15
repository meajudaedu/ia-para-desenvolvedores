"""Suíte de avaliação do assistente do manual (capítulo 14).

uv run python -m cap22.avaliar --versao 1 \
    --salvar-base bases/v1.json
uv run python -m cap22.avaliar --versao 2 \
    --comparar bases/v1.json
    [--detalhes] [--rastro q06] [--juiz] [--otlp URL]

Sem AURORA_PROVEDOR, as respostas vêm de dados/respostas/vN.yaml
(escritas à mão). Recuperação, limiar e métricas rodam de verdade.
"""
import argparse
import json
import os
import sys
from pathlib import Path

from aurora_ia import criar_provedor
from cap07.biblioteca import carregar as carregar_prompt
from cap14.assistente import Assistente
from cap14.montagem import (LIMIAR_COSSENO, LIMIAR_RERANKER,
                            criar_recuperador)

from . import juiz, portao
from .candidatos import provedor_de_respostas
from .dourado import carregar
from .rastreio import (ProvedorRastreado, RecuperadorRastreado,
                       arvore, configurar)
from .suite import resumo, rodar


def montar(versao: int, tracer):
    prompt = carregar_prompt("responder-com-fontes", versao)
    rec = criar_recuperador()
    limiar = LIMIAR_RERANKER if rec.reranker else LIMIAR_COSSENO
    if os.environ.get("AURORA_PROVEDOR",
                      "simulado") == "simulado":
        prov, nome, modelo = (provedor_de_respostas(prompt),
                              "gravado", f"respostas-v{versao}")
    else:
        prov = criar_provedor()
        nome = os.environ["AURORA_PROVEDOR"]
        modelo = os.environ["AURORA_MODELO"]
    assistente = Assistente(RecuperadorRastreado(rec, tracer),
                            ProvedorRastreado(prov, tracer, nome),
                            prompt, modelo, limiar)
    return assistente, prompt, limiar, rec.reranker is not None


def imprimir(r: dict) -> None:
    c, t = r["config"], r["totais"]
    print(c["prompt"])
    print(f"config        embeddings {c['embeddings']}, "
          f"reranker {'sim' if c['reranker'] else 'não'}, "
          f"limiar {c['limiar']}")
    rec, d, q = r["recuperacao"], r["decisao"], r["qualidade"]
    print(f"recuperação   fonte em 1º {rec['acerto@1']}/"
          f"{t['respondiveis']}, entre 4 {rec['acerto@4']}/"
          f"{t['respondiveis']}, MRR {rec['mrr']}")
    print(f"decisão       respondeu "
          f"{d['respondiveis_respondidas']}"
          f"/{t['respondiveis']} respondíveis, recusou "
          f"{d['recusas_certas']}/{t['outras']} outras")
    print(f"fatos         respostas completas {q['completas']}/"
          f"{t['respondiveis']}")
    print(f"fundamentação problemas em "
          f"{', '.join(q['sem_fundamento']) or 'nenhuma'}")
    lat, tok = r["latencia_ms"], r["tokens"]
    print(f"latência      p50 {lat['p50']} ms, "
          f"p95 {lat['p95']} ms, "
          f"busca p50 {lat['recuperar_p50']} ms")
    print(f"tokens        {tok['chamadas']} chamadas; média "
          f"{tok['entrada_media']} entrada, "
          f"{tok['saida_media']} saída")


def detalhes(linhas) -> None:
    for x in linhas:
        marca = "ok " if (x.decisao_certa and not x.problemas
                          and (x.completa or not x.respondeu
                               or not x.item.fatos)) else "-> "
        fatos = (f"fatos {x.fatos}/{len(x.item.fatos)}"
                 if x.item.fatos else "")
        print(f"{marca}{x.item.id} {x.item.tipo:11} "
              f"{x.situacao:18} {fatos}")
        for p in x.problemas:
            print(f"      {p}")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--versao", type=int, default=1)
    a.add_argument("--salvar-base")
    a.add_argument("--comparar")
    a.add_argument("--detalhes", action="store_true")
    a.add_argument("--rastro")
    a.add_argument("--juiz", action="store_true")
    a.add_argument("--otlp")
    op = a.parse_args()
    tracer, memoria = configurar(op.otlp)
    assistente, prompt, limiar, rr = montar(op.versao, tracer)
    linhas = rodar(carregar(), assistente, tracer, memoria)
    r = resumo(linhas, prompt, limiar, rr)
    imprimir(r)
    if op.detalhes:
        detalhes(linhas)
    if op.rastro:
        alvo = next(x for x in linhas if x.item.id == op.rastro)
        memoria.clear()
        with tracer.start_as_current_span("rag.perguntar") as s:
            res = assistente.perguntar(alvo.item.pergunta,
                                       alvo.item.perfil)
            s.set_attribute("rag.situacao", res.situacao)
        print(f"\nrastro de {op.rastro}:")
        print("\n".join(arvore(memoria.get_finished_spans())))
    if op.juiz:
        avaliar_juiz(linhas, op.versao)
    if op.salvar_base:
        Path(op.salvar_base).write_text(
            json.dumps(r, indent=1, ensure_ascii=False) + "\n",
            encoding="utf-8")
        print(f"base salva em {op.salvar_base}")
    if op.comparar:
        base = json.loads(Path(op.comparar).read_text(
            encoding="utf-8"))
        reg, obs = portao.comparar(base, r)
        print(f"\ncomparado com {op.comparar}:")
        for o in obs:
            print(f"  mudou:     {o}")
        for g in reg:
            print(f"  REGRESSÃO: {g}")
        if reg:
            print("portão fechado: a versão nova não passa")
            return 1
        print("portão aberto: nada piorou")
    return 0


def avaliar_juiz(linhas, versao: int) -> None:
    prompt = carregar_prompt("juiz-fundamentacao", 1)
    provedor = juiz.juiz_gravado(prompt)
    humanos = juiz.rotulos().get(f"v{versao}", {})
    pares = []
    print("\njuiz x pessoa x checagem automática:")
    for x in linhas:
        if not x.respondeu or x.item.id not in humanos:
            continue
        v = juiz.julgar(provedor, prompt, "juiz-gravado",
                        x.item.pergunta, x.texto, x.recuperados)
        j = v["veredito"] == "fundamentada"
        h = humanos[x.item.id]
        auto = not x.problemas and x.decisao_certa
        pares.append((h, j, auto))
        if len({h, j, auto}) > 1:
            print(f"  {x.item.id} pessoa {'sim' if h else 'não'}"
                  f", juiz {'sim' if j else 'não'}, automática "
                  f"{'sim' if auto else 'não'}")
            print(f"    {v['motivo']}")
    h, j, au = (list(t) for t in zip(*pares))
    for nome, b in (("juiz", j), ("automática", au)):
        igual = sum(x == y for x, y in zip(h, b))
        print(f"{nome:10} concorda com a pessoa em {igual}/"
              f"{len(h)}; kappa {juiz.kappa(h, b):.2f}")


if __name__ == "__main__":
    sys.exit(main())
