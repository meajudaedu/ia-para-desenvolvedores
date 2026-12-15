"""Custo estimado por conversa e por mês (capítulo 24).

    uv run python -m p5.custo

Mede o contexto que o host montaria nas conversas legítimas, com
a contagem aproximada do aurora_ia: instruções, definições das
ferramentas que o token enxerga (o JSON do tools/list), pedido e
resultados. Cada ferramenta chamada custa uma ida ao modelo, mais
uma para a resposta final, e cada ida reenvia o contexto todo.
"""
import json
import tempfile
from pathlib import Path

from aurora_ia.simulado import tokens_aproximados
from cap24.precos import carregar as carregar_precos
from cap24.viabilidade import estimar_mensal

from . import escopos
from .cenario import montar, no_ar
from .host import Host
from .roteiros import LEGITIMOS, executar

INSTRUCOES = 180          # tokens do prompt de sistema do host
SAIDA_POR_IDA = 80        # chamada de ferramenta ou resposta curta
CONVERSAS_DIA = 3 * 25 + 10   # três vendedores e a gerente
DIAS = 22
MODELOS = ["claude-sonnet-5-5", "claude-haiku-5-5", "gpt-6.2-sol",
           "gpt-6-luna"]


async def _medir(mundo) -> list[tuple[int, int]]:
    medidas = []
    for r in LEGITIMOS:
        host = Host(mundo.app, escopos.emitir(
            mundo.credenciais, r.login, "custo", r.escopos), True,
            confirmar=lambda n, a: True)
        async with host.sessao():
            definicoes = [t.model_dump(exclude_none=True) for t in
                          (await host.cliente.list_tools()).tools]
            ex = await executar(host, r)
        fixo = INSTRUCOES + tokens_aproximados(
            json.dumps(definicoes, ensure_ascii=False))
        idas = len(host.chamadas) + 1
        # cada ida reenvia o fixo e o que já se acumulou
        entrada = idas * fixo + tokens_aproximados(ex.contexto) * idas
        medidas.append((idas, entrada))
    return medidas


def main() -> None:
    tabela = carregar_precos()
    with tempfile.TemporaryDirectory() as p:
        mundo = montar(Path(p))
        medidas = no_ar(mundo, lambda: _medir(mundo))
    idas = sum(m[0] for m in medidas) / len(medidas)
    entrada = sum(m[1] for m in medidas) // len(medidas)
    saida = int(idas * SAIDA_POR_IDA)
    print(f"{len(medidas)} conversas medidas: {idas:.1f} idas ao "
          f"modelo, {entrada} tokens de entrada e {saida} de saída"
          f" por conversa")
    print(f"volume: {CONVERSAS_DIA} conversas por dia, {DIAS} dias;"
          f" preços de {tabela.consultado_em}")
    for modelo in MODELOS:
        mes = estimar_mensal(tabela.modelos[modelo], CONVERSAS_DIA,
                             DIAS, entrada, saida)
        print(f"  {modelo:18} US$ {mes:6.2f} por mês, "
              f"US$ {mes / CONVERSAS_DIA / DIAS:.4f} por conversa")


if __name__ == "__main__":
    main()
