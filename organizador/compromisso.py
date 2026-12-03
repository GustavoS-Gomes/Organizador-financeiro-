
class Compromisso:
    def __init__(
        self,
        descricao: str,
        valor_centavos: int,
        dia_vencimento: int,
        ano_inicio: int,
        mes_inicio: int,
        ano_fim: int,
        mes_fim: int,
    ) -> None:
        # Validação do dia de vencimento
        if not 1 <= dia_vencimento <= 31:
            raise ValueError(
                "O dia de vencimento deve estar entre 1 e 31."
            )

        # Validação dos meses
        if not 1 <= mes_inicio <= 12:
            raise ValueError("Mês de início inválido.")

        if not 1 <= mes_fim <= 12:
            raise ValueError("Mês de término inválido.")

        # Validação do período
        if (ano_fim, mes_fim) < (ano_inicio, mes_inicio):
            raise ValueError(
                "O término não pode ser anterior ao início."
            )

        # Atributos do compromisso
        self.descricao = descricao
        self.valor_centavos = valor_centavos
        self.dia_vencimento = dia_vencimento
        self.ano_inicio = ano_inicio
        self.mes_inicio = mes_inicio
        self.ano_fim = ano_fim
        self.mes_fim = mes_fim

    def ativo_em(self, ano: int, mes: int) -> bool:
        # Validação do mês consultado
        if not 1 <= mes <= 12:
            raise ValueError("Mês consultado inválido.")

        # Comparação das datas
        data_inicio = (self.ano_inicio, self.mes_inicio)
        data_consultada = (ano, mes)
        data_fim = (self.ano_fim, self.mes_fim)

        return data_inicio <= data_consultada <= data_fim
