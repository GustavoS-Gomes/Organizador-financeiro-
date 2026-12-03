
from datetime import date

from organizador.compromisso import Compromisso
from organizador.entrada import Entrada, total_entradas_mes
from organizador.parcelamento import Parcelamento


class ResultadoMensal:
    def __init__(
        self,
        total_entradas: int,
        total_compromissos: int,
    ) -> None:
        self.total_entradas = total_entradas
        self.total_compromissos = total_compromissos
        self.sobra = total_entradas - total_compromissos
        self.deficit = self.sobra < 0
        self.disponivel_distribuicao = max(0, self.sobra)


def total_compromissos_mes(
    compromissos: list[Compromisso],
    parcelamentos: list[Parcelamento],
    ano: int,
    mes: int,
) -> int:
    if type(ano) is not int or type(mes) is not int:
        raise TypeError("O ano e o mês devem ser inteiros.")

    date(ano, mes, 1)

    total = 0

    for compromisso in compromissos:
        if compromisso.ativo_em(ano, mes):
            total += compromisso.valor_centavos

    for parcelamento in parcelamentos:
        if parcelamento.parcela_em(ano, mes) is not None:
            total += parcelamento.valor_parcela_centavos

    return total


def calcular_mes(
    entradas: list[Entrada],
    compromissos: list[Compromisso],
    parcelamentos: list[Parcelamento],
    ano: int,
    mes: int,
) -> ResultadoMensal:
    total_entradas = total_entradas_mes(entradas, ano, mes)

    total_compromissos = total_compromissos_mes(
        compromissos,
        parcelamentos,
        ano,
        mes,
    )

    return ResultadoMensal(
        total_entradas,
        total_compromissos,
    )
