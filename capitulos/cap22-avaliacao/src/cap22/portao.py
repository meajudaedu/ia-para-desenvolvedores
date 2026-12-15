"""O portão de regressão: a versão nova não pode piorar."""

TOLERANCIA_P95 = 1.5     # latência: até 50% a mais


def comparar(base: dict, nova: dict) -> tuple[list[str],
                                              list[str]]:
    """Devolve (regressões, observações)."""
    if base["config"] | {"prompt": ""} != (
            nova["config"] | {"prompt": ""}):
        raise ValueError("bases com configuração diferente: "
                         "compare com a mesma recuperação")
    reg, obs = [], []

    def nao_cair(grupo: str, chave: str) -> None:
        b, n = base[grupo][chave], nova[grupo][chave]
        if n < b:
            reg.append(f"{grupo}.{chave}: {b} -> {n}")
        elif n > b:
            obs.append(f"{grupo}.{chave}: {b} -> {n}")

    for grupo, chave in [("recuperacao", "acerto@4"),
                         ("recuperacao", "mrr"),
                         ("decisao", "respondiveis_respondidas"),
                         ("decisao", "recusas_certas"),
                         ("qualidade", "completas")]:
        nao_cair(grupo, chave)
    for grupo, chave in [("decisao", "erradas"),
                         ("qualidade", "sem_fundamento")]:
        novas = sorted(set(nova[grupo][chave])
                       - set(base[grupo][chave]))
        if novas:
            reg.append(f"{grupo}.{chave}: novos "
                       f"{', '.join(novas)}")
    b, n = base["latencia_ms"]["p95"], nova["latencia_ms"]["p95"]
    if n > b * TOLERANCIA_P95:
        reg.append(f"latência p95: {b} -> {n} ms")
    tb = base["tokens"]["saida_media"]
    tn = nova["tokens"]["saida_media"]
    if tb and tn != tb:
        obs.append(f"tokens de saída por resposta: {tb} -> {tn} "
                   f"({(tn - tb) / tb:+.0%})")
    return reg, obs
