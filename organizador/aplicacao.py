from collections.abc import Mapping, Sequence
from copy import deepcopy
from datetime import date

from organizador.armazenamento import ArmazenamentoSQLite, Planejamento
from organizador.calculo_mensal import ResumoMensal, gerar_resumo_mensal
from organizador.compromisso import Compromisso
from organizador.entrada import Entrada
from organizador.envelope import Envelope
from organizador.fechamento import Fechamento, FechamentoMensal
from organizador.parcelamento import Parcelamento


class Aplicacao:
    def __init__(self, armazenamento: ArmazenamentoSQLite) -> None:
        self._armazenamento = armazenamento
        self._dados, self._revisao = armazenamento.carregar()

    @property
    def iniciado(self) -> bool:
        return self._dados is not None

    @property
    def fechamento(self) -> FechamentoMensal:
        return self._planejamento().fechamento

    def _planejamento(self) -> Planejamento:
        if self._dados is None:
            raise ValueError("Configure primeiro os envelopes.")
        return self._dados

    def _salvar(self, dados: Planejamento) -> None:
        revisao = self._armazenamento.salvar(dados, self._revisao)
        self._dados, self._revisao = dados, revisao

    def iniciar(
        self,
        inicio: date,
        envelopes: Sequence[Envelope],
        saldos: Mapping[str, int],
    ) -> None:
        if self.iniciado:
            raise ValueError("O planejamento já está configurado.")
        servico = FechamentoMensal(inicio, envelopes, saldos)
        self._salvar(Planejamento(servico, [], [], []))

    def resumo(self, mes: date) -> Fechamento | ResumoMensal:
        dados = self._planejamento()
        foto = dados.fechamento.consultar(mes.year, mes.month)
        if foto is not None:
            return foto
        return gerar_resumo_mensal(
            dados.entradas, dados.compromissos, dados.parcelamentos,
            mes.year, mes.month,
        )

    def saldos(self, mes: date) -> dict[str, int]:
        return self.fechamento.saldos_antes_de(mes)

    def cadastrar(self, item: Entrada | Compromisso | Parcelamento) -> None:
        dados = deepcopy(self._planejamento())
        match item:
            case Entrada():
                data = item.data.replace(day=1)
                dados.entradas.append(item)
            case Compromisso():
                data = date(item.ano_inicio, item.mes_inicio, 1)
                date(item.ano_fim, item.mes_fim, 1)
                self._validar_cadastro(item.descricao, item.valor_centavos)
                dados.compromissos.append(item)
            case Parcelamento():
                data = date(item.ano_inicio, item.mes_inicio, 1)
                item.parcela_em(data.year, data.month)
                self._validar_cadastro(
                    item.descricao, item.valor_parcela_centavos
                )
                dados.parcelamentos.append(item)
        if data < dados.fechamento.proximo_mes:
            raise ValueError("O cadastro deve começar em um mês aberto.")
        self._salvar(dados)

    @staticmethod
    def _validar_cadastro(descricao: str, valor: int) -> None:
        if not descricao.strip():
            raise ValueError("Informe uma descrição.")
        if type(valor) is not int or valor <= 0:
            raise ValueError("Informe um valor positivo em centavos.")

    def configurar_envelopes(self, envelopes: Sequence[Envelope]) -> None:
        dados = deepcopy(self._planejamento())
        dados.fechamento.atualizar_envelopes(envelopes)
        self._salvar(dados)

    def apurar_fechamento(
        self,
        mes: date,
        gastos: Mapping[str, int],
        total_real: int,
        coberturas: Mapping[str, str],
        transferencias: Sequence[tuple[str, str, int]],
        *,
        confirmar: bool = False,
    ) -> Fechamento:
        resumo = self.resumo(mes)
        if isinstance(resumo, Fechamento):
            raise ValueError("Este mês já está fechado.")
        if not confirmar:
            return self.fechamento.prever(
                resumo, gastos, total_real,
                coberturas=coberturas, transferencias=transferencias,
            )
        dados = deepcopy(self._planejamento())
        foto = dados.fechamento.fechar(
            resumo, gastos, total_real,
            coberturas=coberturas, transferencias=transferencias,
        )
        self._salvar(dados)
        return foto
