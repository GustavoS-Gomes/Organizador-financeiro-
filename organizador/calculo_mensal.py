from organizador.compromisso import Compromisso
from organizador.entrada import Entrada, apurar_entradas_mes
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


class ParcelaDevida:
    def __init__(
        self,
        parcelamento: Parcelamento,
        numero_parcela: int,
    ) -> None:
        self.parcelamento = parcelamento
        self.numero_parcela = numero_parcela


class ResumoMensal:
    def __init__(
        self,
        ano: int,
        mes: int,
        entradas: list[Entrada],
        compromissos_recorrentes: list[Compromisso],
        parcelas_devidas: list[ParcelaDevida],
        total_entradas: int,
    ) -> None:
        self.ano = ano
        self.mes = mes
        self.entradas = tuple(entradas)
        self.compromissos_recorrentes = tuple(compromissos_recorrentes)
        self.parcelas_devidas = tuple(parcelas_devidas)
        self.total_compromissos_recorrentes = sum(
            compromisso.valor_centavos
            for compromisso in self.compromissos_recorrentes
        )
        self.total_parcelamentos = sum(
            parcela.parcelamento.valor_parcela_centavos
            for parcela in self.parcelas_devidas
        )
        self.resultado = ResultadoMensal(
            total_entradas,
            self.total_compromissos_recorrentes + self.total_parcelamentos,
        )


def gerar_resumo_mensal(
    entradas: list[Entrada],
    compromissos: list[Compromisso],
    parcelamentos: list[Parcelamento],
    ano: int,
    mes: int,
) -> ResumoMensal:
    entradas_do_mes, total_entradas = apurar_entradas_mes(entradas, ano, mes)
    compromissos_ativos = [
        compromisso
        for compromisso in compromissos
        if compromisso.ativo_em(ano, mes)
    ]

    parcelas_devidas = []
    for parcelamento in parcelamentos:
        numero_parcela = parcelamento.parcela_em(ano, mes)
        if numero_parcela is not None:
            parcelas_devidas.append(ParcelaDevida(parcelamento, numero_parcela))

    return ResumoMensal(
        ano,
        mes,
        entradas_do_mes,
        compromissos_ativos,
        parcelas_devidas,
        total_entradas,
    )


def total_compromissos_mes(
    compromissos: list[Compromisso],
    parcelamentos: list[Parcelamento],
    ano: int,
    mes: int,
) -> int:
    resumo = gerar_resumo_mensal([], compromissos, parcelamentos, ano, mes)
    return resumo.resultado.total_compromissos


def calcular_mes(
    entradas: list[Entrada],
    compromissos: list[Compromisso],
    parcelamentos: list[Parcelamento],
    ano: int,
    mes: int,
) -> ResultadoMensal:
    resumo = gerar_resumo_mensal(entradas, compromissos, parcelamentos, ano, mes)
    return resumo.resultado
