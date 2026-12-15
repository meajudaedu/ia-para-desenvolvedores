"""Roda o dia simulado da central e confere os três critérios.

    uv run python -m p4.avaliar

1. Todo chamado recebido está registrado, com tarefa e rascunho.
2. Reprocessar a fila não duplica chamado, rascunho, geração nem
   envio.
3. Nada entra na caixa de saída sem um atendente.
Depois mede a qualidade: fila da triagem, sugestões e alertas.
"""
import sqlite3
import tempfile
from collections import Counter
from email import policy
from email.parser import BytesParser
from pathlib import Path

from .atendente import JaDecidido, SemPermissao, aprovar, recusar
from .cenario import (DADOS, alertas, chamados, montar,
                      receber_tudo, reprocessar_tudo,
                      trabalhador_morre, um)


def esperados() -> dict[str, dict]:
    d = chamados()
    saida = {f"portal:{c['id']}": c for c in d["portal"]}
    for e in d["email"]:
        bruto = (DADOS / "emails" / e["arquivo"]).read_bytes()
        msg = BytesParser(policy=policy.default).parsebytes(bruto)
        saida[f"email:{msg['Message-ID']}"] = e
    return saida


def rodar(pasta: Path) -> dict:
    c = montar(pasta)
    receber_tudo(c, pasta)
    perdida = trabalhador_morre(c)
    c.esvaziar()
    r = {"respostas": Counter(c.respostas),
         "perdida": perdida,
         "geracoes": c.sugeridor.provedor.chamadas,
         "tarefas": dict(c.con.execute(
             "SELECT situacao, count(*) FROM tarefas"
             " GROUP BY situacao").fetchall()),
         "tentativas": um(c.con, "SELECT tentativas FROM tarefas"
                          " WHERE id = ?", perdida)}
    r["geracoes_reprocessando"] = reprocessar_tudo(c)
    agora = c.relogio()
    aprovar(c.con, "portal:P-2001", "diego", agora)
    aprovar(c.con, "portal:P-2009", "patricia", agora,
            texto="Para 12 kg em Goiânia, o frete fica em "
                  "R$ 53,00: R$ 25,00 até 5 kg e R$ 4,00 por kg "
                  "adicional, sem acréscimo em GO.")
    recusar(c.con, "email:<e02.20261214@bompreco.com.br>",
            "patricia", "pedido de desconto vai para o vendedor",
            agora)
    bloqueios = []
    for tentativa in (
            lambda: aprovar(c.con, "portal:P-2001", "diego", agora),
            lambda: aprovar(c.con, "portal:P-2002", "lucas", agora),
            lambda: c.con.execute(
                "INSERT INTO envios VALUES ('portal:P-2003',"
                " 'texto', 'diego', ?)", (agora,))):
        try:
            tentativa()
            bloqueios.append("passou")
        except (JaDecidido, SemPermissao,
                sqlite3.IntegrityError) as e:
            bloqueios.append(type(e).__name__)
    r["bloqueios"] = bloqueios
    r["geracoes_depois"] = reprocessar_tudo(c)
    con = c.con
    r["chamados"] = um(con, "SELECT count(*) FROM chamados")
    r["rascunhos"] = dict(con.execute(
        "SELECT situacao, count(*) FROM rascunhos"
        " GROUP BY situacao").fetchall())
    r["envios"] = um(con, "SELECT count(*) FROM envios")
    r["envios_sem_aprovacao"] = um(
        con, "SELECT count(*) FROM envios e JOIN rascunhos r"
        " USING (referencia) WHERE r.decisao != 'aprovado'"
        " OR r.decidido_por != e.aprovado_por")
    r["eventos"] = um(con, "SELECT count(*) FROM eventos")
    r["alertas"] = alertas(con)
    r["qualidade"] = qualidade(con)
    return r


def qualidade(con) -> dict:
    gab = esperados()
    linhas = con.execute(
        "SELECT t.referencia, t.fila, t.destino, r.situacao"
        " FROM triagens t JOIN rascunhos r USING (referencia)"
    ).fetchall()
    auto = [l for l in linhas if l["destino"] == "automatico"]
    return {
        "triagem_auto": len(auto),
        "triagem_certa": sum(l["fila"] == gab[l["referencia"]]
                             ["fila"] for l in auto),
        "situacao_certa": sum(l["situacao"] == gab[l["referencia"]]
                              ["esperado"] for l in linhas),
        "erradas": [(l["referencia"], l["situacao"],
                     gab[l["referencia"]]["esperado"])
                    for l in linhas
                    if l["situacao"] != gab[l["referencia"]]
                    ["esperado"]],
        "total": len(linhas)}


def main() -> None:
    with tempfile.TemporaryDirectory() as pasta:
        r = rodar(Path(pasta))
    resp = r["respostas"]
    print(f"portal: {resp[202]} aceitos (3 repetidos), "
          f"{resp[401]} recusado por assinatura")
    print(f"chamados registrados: {r['chamados']} de "
          f"{len(esperados())}; tarefas {r['tarefas']}")
    print(f"tarefa {r['perdida']} abandonada por um trabalhador: "
          f"concluída na tentativa {r['tentativas']}")
    print(f"gerações: {r['geracoes']} na primeira passada "
          f"(3 falhas simuladas), {r['geracoes_reprocessando']} "
          f"reprocessando, {r['geracoes_depois']} depois dos envios")
    print(f"rascunhos: {r['rascunhos']}")
    print(f"envios: {r['envios']}, sem aprovação: "
          f"{r['envios_sem_aprovacao']}; tentativas barradas: "
          f"{', '.join(r['bloqueios'])}")
    q = r["qualidade"]
    print(f"triagem automática: {q['triagem_certa']} certas de "
          f"{q['triagem_auto']} (o resto vai para a supervisora)")
    print(f"situação esperada: {q['situacao_certa']} de "
          f"{q['total']}; diferentes: {q['erradas']}")
    for ref, lista in r["alertas"].items():
        for a in lista:
            print(f"alerta {ref[:20]:<20} {a}")


if __name__ == "__main__":
    main()
