"""Um passo do trabalhador: triar, buscar o pedido, rascunhar.

Mesma ordem do capítulo 16: primeiro o efeito, depois a tarefa
concluída. O efeito aqui é gravar o rascunho, com a referência do
chamado como chave. Se o rascunho já existe, o passo não chama o
modelo de novo: repetir a tarefa custa uma consulta, não uma
geração. Nenhum caminho deste arquivo escreve em envios.
"""
import json
import sqlite3

from aurora_ia import ErroTransitorio
from cap16.banco import referencia
from cap16.classificador import Cascata
from cap16.fila import Tarefa, concluir, falhar
from cap16.regras import prioridade
from cap16.triagem import registrar

from .banco import evento
from .caixa import DESCONHECIDO
from .pedidos import descrever
from .sugestao import Sugeridor, Sugestao


def rascunhar(con, erp, sugeridor: Sugeridor, ref: str,
              cliente: str, texto: str, agora: float) -> bool:
    """Grava o rascunho se ainda não existe. True se gerou."""
    if con.execute("SELECT 1 FROM rascunhos WHERE referencia = ?",
                   (ref,)).fetchone():
        return False
    if cliente.startswith(DESCONHECIDO):
        s = Sugestao("remetente")    # nem pedido, nem modelo
    else:
        s = sugeridor.sugerir(texto,
                              descrever(erp, cliente, texto))
    with con:
        cur = con.execute(
            "INSERT INTO rascunhos (referencia, situacao, texto,"
            " fontes, alertas, prompt, gerado_em)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)"
            " ON CONFLICT (referencia) DO NOTHING",
            (ref, s.situacao, s.texto, json.dumps(s.fontes),
             json.dumps(s.alertas, ensure_ascii=False),
             "{0.nome}/v{0.versao}".format(sugeridor.prompt),
             agora))
        if cur.rowcount:
            evento(con, ref, f"rascunho:{s.situacao}", "sistema",
                   agora)
    return cur.rowcount == 1


def processar(con: sqlite3.Connection, erp, t: Tarefa,
              cascata: Cascata, sugeridor: Sugeridor,
              agora: float) -> str:
    c = con.execute("SELECT origem, id_externo, cliente, texto"
                    " FROM chamados WHERE id = ?",
                    (t.chamado_id,)).fetchone()
    ref = referencia(c["origem"], c["id_externo"])
    try:
        d = cascata.decidir(c["texto"])
        registrar(con, ref, d, prioridade(c["texto"]), agora)
        gerou = rascunhar(con, erp, sugeridor, ref, c["cliente"],
                          c["texto"], agora)
    except ErroTransitorio as e:
        return falhar(con, t, str(e), agora, transitorio=True)
    except Exception as e:
        erro = f"{type(e).__name__}: {e}"
        return falhar(con, t, erro, agora, transitorio=False)
    concluir(con, t)
    return "rascunho" if gerou else "ja_tinha"
