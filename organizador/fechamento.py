from calendar import monthrange
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass
from datetime import date

from organizador.calculo_mensal import ResumoMensal, ResultadoMensal
from organizador.distribuicao import distribuir_sobra
from organizador.envelope import Envelope, validar_envelopes
from organizador.movimento import Movimento, RegistroMovimentos, TipoMovimento


@dataclass(frozen=True, init=False)
class Conciliacao:
    total_esperado: int
    total_real: int

    def __init__(self, total_esperado: int, total_real: int) -> None:
        if type(total_esperado) is not int or type(total_real) is not int:
            raise TypeError("Os totais devem ser inteiros em centavos.")
        if total_real < 0:
            raise ValueError("O total real não pode ser negativo.")
        object.__setattr__(self, "total_esperado", total_esperado)
        object.__setattr__(self, "total_real", total_real)

    @property
    def diferenca(self) -> int:
        return self.total_real - self.total_esperado


@dataclass(frozen=True, init=False)
class FechamentoEnvelope:
    nome: str
    percentual: int
    recebido: int
    gasto: int
    saldo_final: int

    def __init__(
        self,
        envelope: Envelope,
        recebido: int,
        gasto: int,
        saldo_final: int,
    ) -> None:
        object.__setattr__(self, "nome", envelope.nome)
        object.__setattr__(self, "percentual", envelope.percentual)
        object.__setattr__(self, "recebido", recebido)
        object.__setattr__(self, "gasto", gasto)
        object.__setattr__(self, "saldo_final", saldo_final)


@dataclass(frozen=True, init=False)
class Fechamento:
    ano: int
    mes: int
    total_entradas: int
    total_compromissos: int
    sobra: int
    envelopes: tuple[FechamentoEnvelope, ...]
    conciliacao: Conciliacao

    def __init__(
        self,
        resumo: ResumoMensal,
        envelopes: tuple[FechamentoEnvelope, ...],
        total_real: int,
    ) -> None:
        self._preencher(
            resumo.ano, resumo.mes, resumo.resultado, envelopes, total_real
        )

    def _preencher(
        self,
        ano: int,
        mes: int,
        resultado: ResultadoMensal,
        envelopes: tuple[FechamentoEnvelope, ...],
        total_real: int,
    ) -> None:
        object.__setattr__(self, "ano", ano)
        object.__setattr__(self, "mes", mes)
        if (
            type(resultado.total_entradas) is not int
            or type(resultado.total_compromissos) is not int
        ):
            raise TypeError("O resumo deve usar centavos inteiros.")
        object.__setattr__(self, "total_entradas", resultado.total_entradas)
        object.__setattr__(
            self, "total_compromissos", resultado.total_compromissos
        )
        object.__setattr__(self, "sobra", resultado.sobra)
        object.__setattr__(self, "envelopes", envelopes)
        total_esperado = sum(envelope.saldo_final for envelope in envelopes)
        object.__setattr__(
            self, "conciliacao", Conciliacao(total_esperado, total_real)
        )

    @classmethod
    def restaurar(
        cls,
        ano: int,
        mes: int,
        total_entradas: int,
        total_compromissos: int,
        envelopes: tuple[FechamentoEnvelope, ...],
        total_real: int,
    ) -> Fechamento:
        date(ano, mes, 1)
        fechamento = cls.__new__(cls)
        fechamento._preencher(
            ano, mes, ResultadoMensal(total_entradas, total_compromissos),
            envelopes, total_real,
        )
        return fechamento


class FechamentoMensal:
    def __init__(
        self,
        inicio: date,
        envelopes: Sequence[Envelope],
        saldos_iniciais: Mapping[str, int],
    ) -> None:
        self._proximo_mes = inicio.replace(day=1)
        self._envelopes = tuple(envelopes)
        self._registro = RegistroMovimentos(self._envelopes)
        self._chaves_envelopes = {
            envelope.nome: envelope.nome for envelope in self._envelopes
        }
        self._fechamentos: dict[tuple[int, int], Fechamento] = {}

        for nome, saldo in saldos_iniciais.items():
            self._registro.registrar_saldo_inicial(
                nome, saldo, self._proximo_mes
            )

    @property
    def movimentos(self) -> tuple[Movimento, ...]:
        """Retorna o histórico com as chaves originais dos envelopes."""
        return self._registro.movimentos

    @property
    def proximo_mes(self) -> date:
        return self._proximo_mes

    @property
    def envelopes(self) -> tuple[Envelope, ...]:
        return self._envelopes

    @property
    def chaves_envelopes(self) -> dict[str, str]:
        return self._chaves_envelopes.copy()

    @classmethod
    def restaurar(
        cls,
        proximo_mes: date,
        envelopes: Sequence[Envelope],
        chaves: Mapping[str, str],
        movimentos: Sequence[Movimento],
        fechamentos: Sequence[Fechamento],
    ) -> FechamentoMensal:
        servico = cls(proximo_mes, envelopes, {})
        if (
            chaves.keys() != servico._chaves_envelopes.keys()
            or len(set(chaves.values())) != len(chaves)
        ):
            raise ValueError("Chaves dos envelopes inconsistentes.")

        servico._chaves_envelopes = dict(chaves)
        configuracao_original = [
            Envelope(chaves[envelope.nome], envelope.percentual)
            for envelope in envelopes
        ]
        servico._registro = RegistroMovimentos.restaurar(
            configuracao_original, movimentos
        )
        for fechamento in fechamentos:
            ano, mes = fechamento.ano, fechamento.mes
            data_fechada = date(ano, mes, monthrange(ano, mes)[1])
            if data_fechada.toordinal() + 1 != proximo_mes.toordinal():
                raise ValueError("Sequência de fechamentos inválida.")
            proximo_mes = date(ano, mes, 1)
        servico._fechamentos = {
            (item.ano, item.mes): item for item in reversed(fechamentos)
        }
        return servico

    def consultar(self, ano: int, mes: int) -> Fechamento | None:
        return self._fechamentos.get((ano, mes))

    def listar_fechamentos(self) -> tuple[Fechamento, ...]:
        """Lista os fechamentos confirmados em ordem decrescente de mês."""
        return tuple(reversed(self._fechamentos.values()))

    def saldos_antes_de(self, mes: date) -> dict[str, int]:
        """Consulta os saldos disponíveis antes do fechamento desse mês."""
        limite = min(mes, self._proximo_mes).replace(day=1)
        anterior = date.fromordinal(limite.toordinal() - 1) if (
            limite > date.min
        ) else date.min
        saldos = {
            nome: self._registro.saldo(chave, ate=anterior)
            for nome, chave in self._chaves_envelopes.items()
        }
        # O saldo inicial é lançado no primeiro dia do mês configurado.
        chaves = {chave: nome for nome, chave in self._chaves_envelopes.items()}
        for item in self.movimentos:
            if (
                item.tipo is TipoMovimento.SALDO_INICIAL
                and item.data == limite
                and item.data > anterior
                and item.destino is not None
            ):
                saldos[chaves[item.destino]] += item.valor_centavos
        return saldos

    def renomear_envelope(self, nome_atual: str, novo_nome: str) -> None:
        chave = self._chave_envelope(nome_atual)
        if not isinstance(novo_nome, str):
            raise TypeError("O nome do envelope deve ser texto.")
        novo_nome = novo_nome.strip()
        if novo_nome == nome_atual:
            return

        configuracao = tuple(
            Envelope(
                novo_nome if envelope.nome == nome_atual else envelope.nome,
                envelope.percentual,
                envelope.politica_sobra,
                (
                    novo_nome
                    if envelope.destino_sobra == nome_atual
                    else envelope.destino_sobra
                ),
            )
            for envelope in self._envelopes
        )
        validar_envelopes(configuracao)
        del self._chaves_envelopes[nome_atual]
        self._chaves_envelopes[novo_nome] = chave
        self._envelopes = configuracao

    def _chave_envelope(self, nome: str) -> str:
        if nome not in self._chaves_envelopes:
            raise ValueError(f"Envelope inexistente: {nome}.")
        return self._chaves_envelopes[nome]

    def atualizar_envelopes(self, envelopes: Sequence[Envelope]) -> None:
        configuracao = tuple(envelopes)
        validar_envelopes(configuracao)
        if {item.nome for item in configuracao} != {
            item.nome for item in self._envelopes
        }:
            raise ValueError("Mantenha os mesmos envelopes na configuração.")
        self._envelopes = configuracao

    def identificar_estouros(
        self, gastos: Mapping[str, int]
    ) -> dict[str, int]:
        estouros = {}
        for nome, valor in gastos.items():
            if type(valor) is not int:
                raise TypeError("O gasto deve ser inteiro em centavos.")
            if valor < 0:
                raise ValueError("O gasto não pode ser negativo.")
            chave = self._chave_envelope(nome)
            diferenca = valor - self._registro.saldo(chave)
            if diferenca > 0:
                estouros[nome] = diferenca
        return estouros

    def fechar(
        self,
        resumo: ResumoMensal,
        gastos: Mapping[str, int],
        total_real: int,
        *,
        coberturas: Mapping[str, str] | None = None,
        transferencias: Sequence[tuple[str, str, int]] = (),
    ) -> Fechamento:
        """Confirma o mês usando o saldo pós-gastos para as transferências.

        A divisão da sobra deste mês só financia movimentos do mês seguinte.
        """
        fechamento, registro, proximo_mes = self._preparar_fechamento(
            resumo, gastos, total_real, coberturas or {}, transferencias
        )
        self._registro = registro
        self._fechamentos[(fechamento.ano, fechamento.mes)] = fechamento
        self._proximo_mes = proximo_mes
        return fechamento

    def prever(
        self,
        resumo: ResumoMensal,
        gastos: Mapping[str, int],
        total_real: int,
        *,
        coberturas: Mapping[str, str] | None = None,
        transferencias: Sequence[tuple[str, str, int]] = (),
    ) -> Fechamento:
        """Simula o fechamento com as mesmas regras da confirmação."""
        fechamento, _, _ = self._preparar_fechamento(
            resumo, gastos, total_real, coberturas or {}, transferencias
        )
        return fechamento

    def _preparar_fechamento(
        self,
        resumo: ResumoMensal,
        gastos: Mapping[str, int],
        total_real: int,
        coberturas: Mapping[str, str],
        transferencias: Sequence[tuple[str, str, int]],
    ) -> tuple[Fechamento, RegistroMovimentos, date]:
        periodo = (resumo.ano, resumo.mes)
        if periodo != (self._proximo_mes.year, self._proximo_mes.month):
            raise ValueError(f"Feche primeiro {self._proximo_mes:%m/%Y}.")

        ultimo_dia = monthrange(*periodo)[1]
        data = date(*periodo, ultimo_dia)
        proximo_mes = date.fromordinal(data.toordinal() + 1)
        estouros = self.identificar_estouros(gastos)
        registro = deepcopy(self._registro)
        self._aplicar_coberturas(
            registro, gastos, estouros, coberturas, data
        )

        for nome, valor in gastos.items():
            if valor > 0:
                registro.registrar_gasto(
                    self._chave_envelope(nome), valor, data
                )

        # A RN14 disponibiliza a divisão da sobra a partir do próximo mês.
        self._aplicar_transferencias(registro, transferencias, data)
        distribuicao = distribuir_sobra(resumo.resultado, self._envelopes)
        for nome, valor in distribuicao.items():
            if valor > 0:
                registro.registrar_divisao_sobra(
                    self._chave_envelope(nome), valor, data
                )

        envelopes = tuple(
            FechamentoEnvelope(
                envelope,
                distribuicao.get(envelope.nome, 0),
                gastos.get(envelope.nome, 0),
                registro.saldo(self._chave_envelope(envelope.nome)),
            )
            for envelope in self._envelopes
        )
        fechamento = Fechamento(resumo, envelopes, total_real)
        return fechamento, registro, proximo_mes

    def _aplicar_coberturas(
        self,
        registro: RegistroMovimentos,
        gastos: Mapping[str, int],
        estouros: Mapping[str, int],
        coberturas: Mapping[str, str],
        data: date,
    ) -> None:
        faltantes = estouros.keys() - coberturas.keys()
        if faltantes:
            nomes = ", ".join(sorted(faltantes))
            raise ValueError(f"Indique a origem da cobertura para {nomes}.")
        if coberturas.keys() - estouros.keys():
            raise ValueError("Só envelopes estourados precisam de cobertura.")

        for destino, valor in estouros.items():
            origem = coberturas[destino]
            chave_origem = self._chave_envelope(origem)
            disponivel = registro.saldo(chave_origem) - gastos.get(origem, 0)
            if origem in estouros or valor > disponivel:
                raise ValueError(f"Cobertura insuficiente em {origem}.")
            registro.transferir(
                chave_origem, self._chave_envelope(destino), valor, data,
                "Cobertura",
            )

    def _aplicar_transferencias(
        self,
        registro: RegistroMovimentos,
        transferencias: Sequence[tuple[str, str, int]],
        data: date,
    ) -> None:
        disponiveis = {
            envelope.nome: registro.saldo(self._chave_envelope(envelope.nome))
            for envelope in self._envelopes
        }
        for origem, destino, valor in transferencias:
            registro.transferir(
                self._chave_envelope(origem), self._chave_envelope(destino),
                valor, data, "Sobra",
            )
            disponiveis[origem] -= valor
            if disponiveis[origem] < 0:
                raise ValueError("A sobra recebida não pode ser repassada.")
