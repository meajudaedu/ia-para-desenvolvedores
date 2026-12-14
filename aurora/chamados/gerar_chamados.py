"""Gera chamados.csv: chamados fictícios da Aurora, rotulados por categoria.

Os textos são montados a partir de frases-modelo, com variações de escrita, erros
de digitação e alguns chamados ambíguos (que falam de mais de um assunto). A
coluna "modelo" diz de qual frase-modelo cada chamado saiu, para separar treino e
teste sem vazamento (capítulo 2). A semente é fixa: o arquivo é sempre o mesmo.

    uv run python aurora/chamados/gerar_chamados.py
"""
import csv
import random
from pathlib import Path

SEMENTE = 2026
POR_CATEGORIA = 150

CLIENTES = ["Hotel Serra Azul", "Colégio Novo Horizonte", "Clínica Bem Viver", "Restaurante Sabor do Cerrado",
            "Supermercado Bom Preço", "Hospital Santa Clara", "Padaria Trigo de Ouro", "Faculdade Atlântico",
            "Shopping Vale Verde", "Academia Movimento"]
PRODUTOS = ["detergente neutro", "papel toalha", "saco de lixo 100 L", "álcool 70%", "luva nitrílica",
            "copo descartável", "papel higiênico rolão", "mop giratório", "sabonete líquido", "papel A4"]

MODELOS = {
    "financeiro": [
        "O boleto do pedido {pedido} veio com valor errado, cobraram {valor} a mais",
        "Preciso da segunda via do boleto que vence dia {dia}",
        "Pagamos a fatura {pedido} mas continua aparecendo como em aberto",
        "Vocês cobraram juros indevidos na nota {pedido}",
        "Podem prorrogar o vencimento do título para o dia {dia}?",
        "O financeiro de vocês mandou cobrança de uma nota que já foi paga",
        "Quero parcelar o débito em aberto em três vezes",
        "Falta o comprovante de pagamento do pedido {pedido} no sistema de vocês",
        "Nosso limite de crédito foi bloqueado sem aviso",
        "A nota fiscal saiu com o CNPJ errado e o pagamento não foi aprovado aqui",
    ],
    "logistica": [
        "O pedido {pedido} ainda não chegou, a previsão era dia {dia}",
        "Chegaram {qtd} caixas de {produto} amassadas",
        "A entrega veio faltando {produto}",
        "O motorista não conseguiu entregar porque o portão estava fechado, podem reagendar?",
        "Recebemos {produto} no lugar de {produto2}",
        "Qual o prazo de entrega para {cidade}?",
        "A transportadora deixou a mercadoria na portaria errada",
        "Preciso devolver {qtd} unidades de {produto} que vieram com defeito",
        "O rastreio do pedido {pedido} não atualiza desde ontem",
        "Entrega chegou depois das 18h e ninguém estava para receber",
    ],
    "sistema": [
        "Não consigo entrar no portal do cliente, aparece senha inválida",
        "O site de pedidos dá erro 500 quando clico em finalizar",
        "O aplicativo fecha sozinho quando abro o histórico de pedidos",
        "Não recebi o e-mail de redefinição de senha",
        "O relatório de compras do mês não carrega no portal",
        "A integração com nosso ERP parou de importar os pedidos",
        "O XML da nota não aparece para download no portal",
        "Esqueci o login do portal, como recupero?",
        "A página do catálogo está muito lenta hoje",
        "O botão de repetir pedido não faz nada",
    ],
    "comercial": [
        "Quero um orçamento de {qtd} fardos de {produto}",
        "Vocês têm {produto} em estoque para pronta entrega?",
        "Gostaria de falar com um vendedor sobre preço para compra mensal",
        "Qual o desconto para pedido acima de {valor}?",
        "Queremos incluir {produto} no nosso contrato de fornecimento",
        "Tem tabela de preços atualizada para {cidade}?",
        "Preciso de uma proposta para abastecer as {qtd} unidades da rede",
        "O preço do {produto} subiu muito, conseguem negociar?",
        "Vocês trabalham com {produto} de outra marca?",
        "Quero cadastrar uma nova filial para comprar com vocês",
    ],
}

# Chamados que falam de mais de um assunto. O rótulo é o assunto que precisa de ação primeiro.
AMBIGUOS = [
    ("A entrega do pedido {pedido} atrasou e mesmo assim o boleto já venceu, como fica a cobrança?", "financeiro"),
    ("O portal mostra o pedido como entregue mas não recebemos nada", "logistica"),
    ("Quero comprar mais {produto}, mas o portal não deixa finalizar o pedido", "sistema"),
    ("Recebemos {produto} errado e já pagaram o boleto, querem o estorno", "financeiro"),
    ("O vendedor prometeu desconto mas a nota veio sem desconto", "financeiro"),
    ("Pedido {pedido} veio incompleto, podem mandar orçamento do que faltou?", "logistica"),
    ("O site não mostra o estoque de {produto}, vocês têm disponível?", "comercial"),
    ("A nota do pedido {pedido} não aparece no portal para o contador baixar", "sistema"),
]

PREFIXOS = ["", "", "", "Bom dia. ", "Boa tarde, ", "Olá, ", "Prezados, ", "URGENTE: ", "Oi, tudo bem? "]
SUFIXOS = ["", "", "", " Obrigado.", " Aguardo retorno.", " Att.", " Por favor, verifiquem.", " Isso é a terceira vez!"]
ERROS = [("ç", "c"), ("ã", "a"), ("ê", "e"), ("não", "nao"), ("vocês", "vcs"), ("para", "pra"), ("está", "ta")]


def preencher(modelo: str, r: random.Random) -> str:
    p1, p2 = r.sample(PRODUTOS, 2)
    return modelo.format(pedido=r.randint(10100, 10999), valor=f"R$ {r.randint(80, 4000)},00",
                         dia=r.randint(1, 28), qtd=r.choice([2, 3, 5, 10, 12, 20]), produto=p1,
                         produto2=p2, cidade=r.choice(["Goiânia", "Brasília", "Anápolis", "Palmas", "Uberlândia"]))


def baguncar(texto: str, r: random.Random) -> str:
    if texto[-1] not in ".?!":
        texto += "."
    prefixo = r.choice(PREFIXOS)
    if prefixo.endswith(", "):
        texto = texto[0].lower() + texto[1:]
    texto = prefixo + texto + r.choice(SUFIXOS)
    for de, para in r.sample(ERROS, k=r.choice([0, 0, 1, 2])):
        texto = texto.replace(de, para)
    return texto.lower() if r.random() < 0.15 else texto


def prioridade(categoria: str, texto: str, r: random.Random) -> str:
    t = texto.lower()
    if "urgente" in t or "terceira vez" in t or "erro 500" in t or "parou" in t:
        return "alta"
    if categoria in ("financeiro", "sistema") and r.random() < 0.4:
        return "alta"
    return r.choice(["media", "media", "baixa"])


def gerar() -> list[dict[str, str]]:
    r = random.Random(SEMENTE)
    linhas = []
    for categoria, modelos in MODELOS.items():
        for _ in range(POR_CATEGORIA):
            n = r.randrange(len(modelos))
            texto = baguncar(preencher(modelos[n], r), r)
            linhas.append({"texto": texto, "categoria": categoria, "prioridade": prioridade(categoria, texto, r),
                           "modelo": f"{categoria}-{n:02d}"})
    for _ in range(60):
        n = r.randrange(len(AMBIGUOS))
        modelo, categoria = AMBIGUOS[n]
        texto = baguncar(preencher(modelo, r), r)
        linhas.append({"texto": texto, "categoria": categoria, "prioridade": prioridade(categoria, texto, r),
                       "modelo": f"ambiguo-{n:02d}"})
    r.shuffle(linhas)
    for i, linha in enumerate(linhas, start=1):
        linha["cliente"] = r.choice(CLIENTES)
        linha["id"] = str(i)
    return linhas


if __name__ == "__main__":
    destino = Path(__file__).with_name("chamados.csv")
    linhas = gerar()
    with destino.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["id", "cliente", "texto", "categoria", "prioridade", "modelo"])
        w.writeheader()
        w.writerows(linhas)
    print(f"{len(linhas)} chamados gravados em {destino}")
