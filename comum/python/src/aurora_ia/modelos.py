"""Tipos de dados trocados entre a aplicação e qualquer provedor de IA."""
from dataclasses import dataclass, field
from typing import Any, Literal

Papel = Literal["system", "user", "assistant"]
MotivoDeParada = Literal["fim", "limite", "ferramenta", "recusa"]


@dataclass(frozen=True, slots=True)
class Anexo:
    """Imagem ou PDF enviado junto com a mensagem (capítulo 12)."""

    tipo: str            # image/png, image/jpeg, image/webp ou application/pdf
    dados: bytes
    nome: str = "documento"


@dataclass(frozen=True, slots=True)
class Ferramenta:
    """Função que a aplicação oferece ao modelo (capítulo 11).

    parametros é um JSON Schema de objeto. O modelo só pede a chamada;
    quem executa é sempre a aplicação.
    """

    nome: str
    descricao: str
    parametros: dict[str, Any]


@dataclass(frozen=True, slots=True)
class ChamadaDeFerramenta:
    id: str
    nome: str
    argumentos: str      # JSON em texto, do jeito que o modelo mandou


@dataclass(frozen=True, slots=True)
class ResultadoDeFerramenta:
    id: str              # o mesmo id da chamada
    conteudo: str
    erro: bool = False


@dataclass(frozen=True, slots=True)
class Mensagem:
    papel: Papel
    conteudo: str
    anexos: tuple[Anexo, ...] = ()
    chamadas: tuple[ChamadaDeFerramenta, ...] = ()
    resultados: tuple[ResultadoDeFerramenta, ...] = ()
    # Itens originais da resposta do provedor, devolvidos na volta do
    # ciclo de ferramentas (raciocínio da OpenAI, blocos da Anthropic).
    itens_do_provedor: tuple[Any, ...] = field(default=(), compare=False)


@dataclass(frozen=True, slots=True)
class Resposta:
    """Resposta normalizada de um provedor.

    Cada provedor conta tokens de um jeito; o adaptador de cada um converte
    para esta forma:
      tokens_entrada  tokens de entrada cobrados a preço cheio
      tokens_cache    tokens de entrada lidos do cache (preço reduzido)
      tokens_saida    tokens gerados pelo modelo
    motivo_parada diz por que o modelo parou: fim, limite (acabaram os
    tokens de saída), ferramenta (pediu chamadas) ou recusa.
    """

    texto: str
    modelo: str
    tokens_entrada: int
    tokens_saida: int
    tokens_cache: int = 0
    chamadas: tuple[ChamadaDeFerramenta, ...] = ()
    motivo_parada: MotivoDeParada = "fim"
    itens_do_provedor: tuple[Any, ...] = field(default=(), compare=False)

    def __post_init__(self) -> None:
        if min(self.tokens_entrada, self.tokens_saida, self.tokens_cache) < 0:
            raise ValueError("contagem de tokens não pode ser negativa")

    def como_mensagem(self) -> Mensagem:
        """A resposta como mensagem do assistente, para continuar a conversa."""
        return Mensagem("assistant", self.texto, chamadas=self.chamadas,
                        itens_do_provedor=self.itens_do_provedor)
