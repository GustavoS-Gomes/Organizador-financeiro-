from collections.abc import Sequence

from organizador.calculo_mensal import ResultadoMensal
from organizador.envelope import Envelope, validar_envelopes


def distribuir_sobra(
    resultado: ResultadoMensal,
    envelopes: Sequence[Envelope],
) -> dict[str, int]:
    """Calcula a distribuição em centavos, sem registrar movimentos."""
    sobra = resultado.disponivel_distribuicao
    if type(sobra) is not int:
        raise TypeError("A sobra deve ser inteira em centavos.")
    if sobra <= 0:
        return {}

    validar_envelopes(envelopes)
    valores: dict[str, int] = {}
    restos: list[tuple[int, str]] = []
    for envelope in envelopes:
        valor, resto = divmod(sobra * envelope.percentual, 100)
        valores[envelope.nome] = valor
        restos.append((resto, envelope.nome))

    centavos_residuais = sobra - sum(valores.values())
    restos.sort(key=lambda resto: (-resto[0], resto[1]))
    for _, nome in restos[:centavos_residuais]:
        valores[nome] += 1

    return valores
