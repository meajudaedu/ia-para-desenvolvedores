"""Gera os chamados com o jargão interno da Aurora (fictícios).

Cada fila tem modelos de frase de treino e modelos guardados só
para o teste. Assim o teste mede se o classificador entendeu o
jargão, e não se decorou as frases do treino.

uv run python -m cap15.gerar_dados
"""
import csv
import random
from pathlib import Path

DADOS = Path(__file__).resolve().parents[2] / "dados"

VALORES = {
    "cliente": ["Mercado Bom Preço", "Atacadão Serra",
                "Empório Central", "Atacado Cerrado",
                "Supermercado Lago", "Armazém Vila"],
    "dep": ["Goiânia", "Brasília"],
    "n": ["12", "38", "105", "7", "64", "230"],
    "dias": ["3", "16", "20", "45"],
    "transp": ["Rápido Goiás", "TransPlanalto", "Via Centro"],
}

FILAS = {
    "financeiro": {
        "treino": [
            "pedido do {cliente} caiu na trava de crédito, preciso de liberação",
            "{cliente} pagou o boleto e a baixa não entrou",
            "título do {cliente} está na régua há {dias} dias, ainda dá pra faturar?",
            "retorno do banco de hoje não veio, os títulos continuam em aberto",
            "o Pix do {cliente} não conciliou no extrato",
            "deu 403 de crédito no pedido do {cliente}",
            "cliente {cliente} quer parcelar o título vencido",
            "limite do {cliente} estourou com o pedido de {n} caixas",
        ],
        "teste": [
            "a liberação do pedido do {cliente} não saiu até agora",
            "compensou o boleto do {cliente} mas segue como em aberto",
            "o {cliente} está travado por título atrasado de {dias} dias",
            "comprovante de Pix do {cliente} chegou e não bateu com o banco",
        ],
    },
    "logistica": {
        "treino": [
            "romaneio de {dep} saiu sem a carga do {cliente}",
            "a reserva do pedido do {cliente} caiu antes do faturamento",
            "{dep} zerado de {n} itens, o portal ainda mostra saldo",
            "a {transp} não passou para a coleta em {dep}",
            "canhoto da entrega do {cliente} não voltou",
            "carga do {cliente} chegou com avaria em {n} caixas",
            "a rota de amanhã de {dep} está sem motorista",
            "webhook da {transp} parou de mandar a situação da entrega",
        ],
        "teste": [
            "a {transp} entregou no endereço errado do {cliente}",
            "pedido do {cliente} perdeu a separação depois de dois dias parado",
            "falta mercadoria em {dep} para fechar o pedido de {n} unidades",
            "o motorista voltou com {n} volumes do {cliente} recusados",
        ],
    },
    "sistema": {
        "treino": [
            "portal travado na tela de pedido para o {cliente}",
            "a tela de títulos abre em branco",
            "integração devolvendo 401 desde cedo",
            "a fila de faturamento encheu, tem job na fila de mortos",
            "depois do deploy de ontem o botão de reenviar sumiu",
            "lentidão no portal, mais de {n} segundos para abrir pedido",
            "a flag do novo checkout ligou para todo mundo",
            "o arquivo SFTP do {cliente} não foi importado",
        ],
        "teste": [
            "o sistema congela quando o {cliente} tenta salvar o carrinho",
            "token de serviço vencido, a API recusa tudo",
            "jobs de e-mail parados há {n} minutos",
            "erro 500 ao gerar o relatório de vendas",
        ],
    },
    "comercial": {
        "treino": [
            "{cliente} pediu desconto fora da tabela para {n} caixas",
            "preciso da aprovação da Helena para a proposta do {cliente}",
            "a faixa de {n} unidades não aplicou os 5%",
            "campanha de dezembro acumula com a faixa?",
            "o {cliente} quer a tabela nova antes de fechar",
            "comissão do representante veio menor este mês",
            "meta do mês: o pedido do {cliente} entra na conta?",
            "vendedor quer dar mais 3 pontos de desconto ao {cliente}",
        ],
        "teste": [
            "o {cliente} achou o preço da tabela alto e quer negociar",
            "proposta com desconto acima do permitido precisa de quem?",
            "por que o pedido de {n} unidades não ganhou desconto?",
            "o representante da região quer revisar a comissão",
        ],
    },
    "fiscal": {
        "treino": [
            "nota do {cliente} voltou denegada",
            "rejeição na NF-e do pedido do {cliente}",
            "preciso de uma CC-e para corrigir o endereço do {cliente}",
            "SEFAZ fora e as notas estão em contingência",
            "{cliente} pediu o XML da nota de novembro",
            "CFOP errado na nota de transferência para {dep}",
            "nota de devolução do {cliente} ainda não foi emitida",
            "certificado digital vence em {dias} dias",
        ],
        "teste": [
            "a nota do {cliente} não foi autorizada pela Receita estadual",
            "o {cliente} recebeu a nota com o CNPJ errado",
            "o cliente quer o arquivo da nota para o contador",
            "emitimos em contingência e ainda não transmitimos",
        ],
    },
}


ABERTURAS = ["", "", "bom dia, ", "urgente: ", "pessoal, ",
             "oi, "]
FECHOS = ["", "", " pode ver?", " obrigado", " alguém ajuda?"]


def preencher(modelo: str, sorteio: random.Random) -> str:
    valores = {k: sorteio.choice(v) for k, v in VALORES.items()}
    texto = modelo.format(**valores)
    return (sorteio.choice(ABERTURAS) + texto
            + sorteio.choice(FECHOS))


def gerar(semente: int = 15) -> dict[str, list[tuple[str, str]]]:
    sorteio = random.Random(semente)
    conjuntos = {"treino": [], "teste": []}
    for fila, modelos in FILAS.items():
        for parte, por_modelo in (("treino", 20), ("teste", 10)):
            for modelo in modelos[parte]:
                textos = {preencher(modelo, sorteio)
                          for _ in range(por_modelo * 3)}
                for texto in sorted(textos)[:por_modelo]:
                    conjuntos[parte].append((texto, fila))
    for linhas in conjuntos.values():
        sorteio.shuffle(linhas)
    return conjuntos


def main() -> None:
    DADOS.mkdir(exist_ok=True)
    for parte, linhas in gerar().items():
        with open(DADOS / f"{parte}.csv", "w", newline="",
                  encoding="utf-8") as f:
            escritor = csv.writer(f)
            escritor.writerow(["texto", "fila"])
            escritor.writerows(linhas)
        print(f"{parte}: {len(linhas)} chamados")


if __name__ == "__main__":
    main()
