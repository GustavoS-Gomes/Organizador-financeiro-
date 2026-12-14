from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from enum import Enum

from organizador.envelope import Envelope, validar_envelopes


class TipoMovimento(Enum):
    SALDO_INICIAL = "saldo_inicial"
    DIVISAO_SOBRA = "divisao_sobra"
    GASTO = "gasto"
    TRANSFERENCIA = "transferencia"


@dataclass(frozen=True, init=False)
class Movimento:
    tipo: TipoMovimento
    valor_centavos: int
    data: date
    origem: str | None
    destino: str | None
    motivo: str | None

    def __init__(
        self,
        tipo: TipoMovimento,
        valor_centavos: int,
        data: date,
        origem: str | None = None,
        destino: str | None = None,
        motivo: str | None = None,
    ) -> None:
        object.__setattr__(self, "tipo", tipo)
        object.__setattr__(self, "valor_centavos", valor_centavos)
        object.__setattr__(self, "data", data)
        object.__setattr__(self, "origem", origem)
        object.__setattr__(self, "destino", destino)
        object.__setattr__(self, "motivo", motivo)

    def efeito_em(self, nome: str) -> int:
        if self.origem == nome:
            return -self.valor_centavos
        if self.destino == nome:
            return self.valor_centavos
        return 0


class RegistroMovimentos:
    def __init__(self, envelopes: Sequence[Envelope]) -> None:
        validar_envelopes(envelopes)
        self._nomes = {envelope.nome for envelope in envelopes}
        self._movimentos: list[Movimento] = []

    @classmethod
    def restaurar(
        cls, envelopes: Sequence[Envelope], movimentos: Sequence[Movimento]
    ) -> RegistroMovimentos:
        registro = cls(envelopes)
        for item in movimentos:
            match item.tipo:
                case TipoMovimento.SALDO_INICIAL:
                    registro.registrar_saldo_inicial(
                        item.destino or "", item.valor_centavos, item.data
                    )
                case TipoMovimento.DIVISAO_SOBRA:
                    registro.registrar_divisao_sobra(
                        item.destino or "", item.valor_centavos, item.data
                    )
                case TipoMovimento.GASTO:
                    registro.registrar_gasto(
                        item.origem or "", item.valor_centavos, item.data,
                        item.motivo,
                    )
                case TipoMovimento.TRANSFERENCIA:
                    registro.transferir(
                        item.origem or "", item.destino or "",
                        item.valor_centavos, item.data, item.motivo,
                    )
        return registro

    @property
    def movimentos(self) -> tuple[Movimento, ...]:
        return tuple(self._movimentos)

    def saldo(self, nome: str, ate: date | None = None) -> int:
        self._validar_envelope(nome)
        return sum(
            movimento.efeito_em(nome)
            for movimento in self._movimentos
            if ate is None or movimento.data <= ate
        )

    def registrar_saldo_inicial(
        self, destino: str, valor_centavos: int, data: date
    ) -> Movimento:
        self._validar_envelope(destino)
        if any(
            movimento.destino == destino
            and movimento.tipo is TipoMovimento.SALDO_INICIAL
            for movimento in self._movimentos
        ):
            raise ValueError("O envelope já tem saldo inicial registrado.")
        movimento = Movimento(
            TipoMovimento.SALDO_INICIAL, valor_centavos, data, destino=destino
        )
        return self._registrar(movimento)

    def registrar_gasto(
        self,
        origem: str,
        valor_centavos: int,
        data: date,
        motivo: str | None = None,
    ) -> Movimento:
        self._validar_envelope(origem)
        movimento = Movimento(
            TipoMovimento.GASTO,
            valor_centavos,
            data,
            origem=origem,
            motivo=motivo,
        )
        return self._registrar(movimento)

    def registrar_divisao_sobra(
        self, destino: str, valor_centavos: int, data: date
    ) -> Movimento:
        self._validar_envelope(destino)
        movimento = Movimento(
            TipoMovimento.DIVISAO_SOBRA, valor_centavos, data, destino=destino
        )
        return self._registrar(movimento)

    def transferir(
        self,
        origem: str,
        destino: str,
        valor_centavos: int,
        data: date,
        motivo: str | None = None,
    ) -> Movimento:
        self._validar_envelope(origem)
        self._validar_envelope(destino)
        if origem == destino:
            raise ValueError("A transferência exige envelopes distintos.")
        movimento = Movimento(
            TipoMovimento.TRANSFERENCIA,
            valor_centavos,
            data,
            origem=origem,
            destino=destino,
            motivo=motivo,
        )
        return self._registrar(movimento)

    def _validar_envelope(self, nome: str) -> None:
        if nome not in self._nomes:
            raise ValueError(f"Envelope inexistente: {nome}.")

    def _registrar(self, movimento: Movimento) -> Movimento:
        valor = movimento.valor_centavos
        if type(valor) is not int:
            raise TypeError("O valor deve ser inteiro em centavos.")
        minimo = 0 if movimento.tipo is TipoMovimento.SALDO_INICIAL else 1
        if valor < minimo:
            raise ValueError("Valor inválido para o tipo de movimento.")
        if type(movimento.data) is not date:
            raise TypeError("A data deve ser do tipo date.")

        if movimento.origem is not None:
            self._validar_debito(movimento, movimento.origem)

        self._movimentos.append(movimento)
        return movimento

    def _validar_debito(self, movimento: Movimento, origem: str) -> None:
        saldo = self.saldo(origem, ate=movimento.data)
        saldo -= movimento.valor_centavos
        if saldo < 0:
            raise ValueError("Saldo insuficiente no envelope de origem.")

        # Débitos retroativos precisam preservar os saldos seguintes.
        futuros = sorted(
            (item for item in self._movimentos if item.data > movimento.data),
            key=lambda item: item.data,
        )
        for item in futuros:
            saldo += item.efeito_em(origem)
            if saldo < 0:
                raise ValueError("O débito deixaria saldo negativo.")
