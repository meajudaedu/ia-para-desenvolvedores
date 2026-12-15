"""Um provedor cai: reserva, disjuntor, cache e auditoria.

uv run python -m cap21.falhas
"""
from pathlib import Path

import yaml
from aurora_ia import banco_aurora

from .empresas import DADOS, Contexto, carregar
from .fio import provedor_falso
from .gravadas import emails, remetentes, textos
from .servico import montar


class Relogio:
    def __init__(self) -> None:
        self.agora = 0.0

    def __call__(self) -> float:
        return self.agora


# Falhas programadas em cada "servidor" falso (status HTTP).
FALHAS = {"openai": [503, 503, 503], "ollama-local": [503]}


def main() -> None:
    relogio, servidores = Relogio(), {}

    def fabrica(rota: dict):
        p, s = provedor_falso(rota["formato"], textos(),
                              FALHAS.get(rota["nome"]))
        servidores[rota["nome"]] = s
        return p

    boreal = yaml.safe_load(Path(
        DADOS / "remetentes-boreal.yaml").read_text())
    svc = montar(carregar(), fabrica,
                 {"aurora": banco_aurora(),
                  "boreal": banco_aurora()},
                 {"aurora": remetentes(), "boreal": boreal},
                 relogio=relogio)
    marina = Contexto("aurora", "marina")
    joana = Contexto("boreal", "atendimento")
    e = emails()
    e_boreal = (DADOS / "emails" / "boreal-reposicao.eml"
                ).read_text(encoding="utf-8")
    passos = [(marina, "01", e["01-pedido-completo"]),
              (marina, "04", e["04-instrucao-embutida"]),
              (marina, "07", e["07-resposta-corrigida"]),
              (marina, "01", e["01-pedido-completo"]),
              ("+31 s", None, None),
              (marina, "02", e["02-unidade-diferente"]),
              (joana, "B1", e_boreal),
              (joana, "B1", e_boreal)]
    rot = svc.instalacoes["aurora"].pilha.roteador
    for ctx, nome, bruto in passos:
        if bruto is None:
            relogio.agora += 31
            print("-- 31 segundos depois --")
            continue
        n = len(svc.instalacoes[ctx.empresa]
                .pilha.roteador.eventos)
        res = svc.processar(ctx, bruto)
        ev = svc.instalacoes[ctx.empresa].pilha.roteador.eventos
        print(f"{ctx.empresa} e-mail {nome}: {res.destino}")
        for linha in ev[n:]:
            print(f"   {linha}")
    print(f"disjuntor da rota openai: "
          f"{rot.rotas[0].disjuntor.estado}")
    for ctx in (marina, joana):
        print(f"\nauditoria vista por {ctx.empresa}:")
        for u, _, origem, modelo, ent, sai, sha, fim in (
                svc.auditoria.consultar(ctx)):
            print(f"  {u:11} {origem:12} {ent:5} {sai:4} "
                  f"{sha[:8]} {fim}")
    print("\npedidos HTTP recebidos: " + ", ".join(
        f"{n} {len(s.recebidos)}" for n, s in servidores.items()))


if __name__ == "__main__":
    main()
