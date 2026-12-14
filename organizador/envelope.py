from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum


class PoliticaSobra(Enum):
    MANTER = "manter"
    MOVER = "mover"


@dataclass(frozen=True, init=False)
class Envelope:
    nome: str
    percentual: int
    politica_sobra: PoliticaSobra
    destino_sobra: str | None

    def __init__(
        self,
        nome: str,
        percentual: int,
        politica_sobra: PoliticaSobra = PoliticaSobra.MANTER,
        destino_sobra: str | None = None,
    ) -> None:
        if not isinstance(nome, str):
            raise TypeError("O nome do envelope deve ser texto.")
        nome = nome.strip()
        if not nome:
            raise ValueError("O nome do envelope não pode estar vazio.")
        if type(percentual) is not int:
            raise TypeError("O percentual deve ser inteiro.")
        if not 0 <= percentual <= 100:
            raise ValueError("O percentual deve estar entre 0 e 100.")
        if not isinstance(politica_sobra, PoliticaSobra):
            raise TypeError("A política de sobra deve ser uma PoliticaSobra.")

        if destino_sobra is not None:
            if not isinstance(destino_sobra, str):
                raise TypeError("O destino da sobra deve ser texto.")
            destino_sobra = destino_sobra.strip()
        if politica_sobra is PoliticaSobra.MOVER:
            if not destino_sobra or destino_sobra == nome:
                raise ValueError("Escolha outro envelope como destino.")
        elif destino_sobra is not None:
            raise ValueError("A política de manter dispensa destino.")

        object.__setattr__(self, "nome", nome)
        object.__setattr__(self, "percentual", percentual)
        object.__setattr__(self, "politica_sobra", politica_sobra)
        object.__setattr__(self, "destino_sobra", destino_sobra)


def validar_envelopes(envelopes: Sequence[Envelope]) -> None:
    nomes = {envelope.nome for envelope in envelopes}
    if len(nomes) != len(envelopes):
        raise ValueError("Os nomes dos envelopes devem ser únicos.")
    if sum(envelope.percentual for envelope in envelopes) != 100:
        raise ValueError("Os percentuais dos envelopes devem somar 100%.")

    for envelope in envelopes:
        destino = envelope.destino_sobra
        if destino is not None and destino not in nomes:
            raise ValueError(f"Envelope de destino inexistente: {destino}.")
