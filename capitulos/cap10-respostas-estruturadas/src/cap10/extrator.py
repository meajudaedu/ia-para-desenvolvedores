"""Do e-mail ao pedido validado.

Política para cada falha:
  remetente desconhecido   revisão, sem chamar o modelo
  recusa ou corte          revisão
  JSON fora do contrato    uma correção; depois, revisão
  regra de negócio         revisão (o modelo não "conserta")
  não é pedido             encaminhar ao comercial
"""
import email
import sqlite3
from dataclasses import dataclass, field
from email.utils import parseaddr

from aurora_ia import Mensagem, estrito
from cap07.biblioteca import carregar, renderizar
from pydantic import ValidationError

from .modelos import ItemDoErp, PedidoExtraido, PedidoParaErp
from .validacao import pendencias

PROMPT = carregar("extrair-pedido", 1)
ESQUEMA = estrito(PedidoExtraido.model_json_schema())


@dataclass
class Resultado:
    destino: str              # pronto, revisao ou encaminhar
    motivos: list[str] = field(default_factory=list)
    pedido: PedidoParaErp | None = None
    extraido: PedidoExtraido | None = None
    chamadas: int = 0


def catalogo(erp: sqlite3.Connection) -> str:
    linhas = erp.execute(
        "SELECT sku, descricao, unidade FROM produtos")
    return "\n".join(" | ".join(l) for l in linhas)


def ler_email(bruto: str) -> tuple[str, str]:
    """Remetente e texto (cabeçalhos úteis + corpo)."""
    msg = email.message_from_string(bruto)
    remetente = parseaddr(msg["From"])[1].lower()
    texto = (f"Subject: {msg['Subject']}\n"
             f"Date: {msg['Date']}\n\n{msg.get_payload()}")
    return remetente, texto


def _erros(e: ValidationError) -> str:
    return "\n".join(
        f"- {'.'.join(map(str, x['loc']))}: {x['msg']}"
        for x in e.errors())


def extrair(texto: str, provedor, modelo: str, cat: str,
            correcoes: int = 1) -> Resultado:
    msgs = renderizar(PROMPT, catalogo=cat, email=texto)
    for tentativa in range(1, correcoes + 2):
        r = provedor.gerar(msgs, modelo=modelo,
                           max_tokens=PROMPT.max_tokens,
                           esquema=ESQUEMA)
        if r.motivo_parada in ("recusa", "limite"):
            return Resultado("revisao", [
                f"o modelo parou por {r.motivo_parada}"],
                chamadas=tentativa)
        try:
            pedido = PedidoExtraido.model_validate_json(
                r.texto)
            return Resultado("pronto", extraido=pedido,
                             chamadas=tentativa)
        except ValidationError as e:
            erros = _erros(e)
        msgs = [*msgs, r.como_mensagem(), Mensagem(
            "user", "O JSON não passou na validação:\n"
            f"{erros}\nDevolva o JSON completo, corrigido.")]
    return Resultado("revisao", [f"JSON inválido:\n{erros}"],
                     chamadas=tentativa)


def processar(bruto: str, provedor, modelo: str,
              erp: sqlite3.Connection,
              remetentes: dict[str, int]) -> Resultado:
    remetente, texto = ler_email(bruto)
    cliente = remetentes.get(remetente)
    if cliente is None:
        return Resultado("revisao", [
            f"remetente desconhecido: {remetente}"])
    r = extrair(texto, provedor, modelo, catalogo(erp))
    if r.extraido is None:
        return r
    if not r.extraido.e_pedido:
        r.destino, r.motivos = "encaminhar", ["não é pedido"]
        return r
    if problemas := pendencias(r.extraido, erp):
        r.destino, r.motivos = "revisao", problemas
        return r
    r.pedido = PedidoParaErp(cliente_id=cliente, itens=[
        ItemDoErp(sku=i.sku, quantidade=i.quantidade)
        for i in r.extraido.itens])
    return r
