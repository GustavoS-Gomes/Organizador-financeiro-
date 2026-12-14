
from datetime import date


class Entrada:
    def __init__(
        self,
        descricao: str,
        valor_centavos: int,
        data: date,
    ) -> None:
        if not isinstance(descricao, str):
            raise TypeError("A descrição deve ser uma string.")

        if not descricao.strip():
            raise ValueError("A descrição não pode estar vazia.")

        if type(valor_centavos) is not int:
            raise TypeError("O valor deve ser inteiro em centavos.")

        if valor_centavos <= 0:
            raise ValueError("O valor deve ser maior que zero.")

        if type(data) is not date:
            raise TypeError("A data deve ser do tipo date.")

        self.descricao = descricao
        self.valor_centavos = valor_centavos
        self.data = data

    def pertence_ao_mes(self, ano: int, mes: int) -> bool:
        _validar_periodo(ano, mes)

        return (
            self.data.year == ano
            and self.data.month == mes
        )


def _validar_periodo(ano: int, mes: int) -> None:
    if type(ano) is not int or type(mes) is not int:
        raise TypeError("O ano e o mês devem ser inteiros.")

    date(ano, mes, 1)


def total_entradas_mes(
    entradas: list[Entrada],
    ano: int,
    mes: int,
) -> int:
    _, total = apurar_entradas_mes(entradas, ano, mes)
    return total


def apurar_entradas_mes(
    entradas: list[Entrada],
    ano: int,
    mes: int,
) -> tuple[list[Entrada], int]:
    _validar_periodo(ano, mes)

    entradas_do_mes = []
    total = 0

    for entrada in entradas:
        if entrada.pertence_ao_mes(ano, mes):
            entradas_do_mes.append(entrada)
            total += entrada.valor_centavos

    return entradas_do_mes, total
