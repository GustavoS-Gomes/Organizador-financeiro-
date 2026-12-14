import json
import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from organizador.compromisso import Compromisso
from organizador.entrada import Entrada
from organizador.envelope import Envelope, PoliticaSobra
from organizador.fechamento import (
    Fechamento,
    FechamentoEnvelope,
    FechamentoMensal,
)
from organizador.movimento import Movimento, TipoMovimento
from organizador.parcelamento import Parcelamento


class ConflitoDeRevisao(RuntimeError):
    """Outra sessão já gravou uma revisão mais recente."""


class Planejamento:
    def __init__(
        self,
        fechamento: FechamentoMensal,
        entradas: list[Entrada],
        compromissos: list[Compromisso],
        parcelamentos: list[Parcelamento],
    ) -> None:
        self.fechamento = fechamento
        self.entradas = list(entradas)
        self.compromissos = list(compromissos)
        self.parcelamentos = list(parcelamentos)


def _centavos(valor: int) -> int:
    if type(valor) is not int:
        raise TypeError("Valores monetários devem usar centavos inteiros.")
    return valor


def _serializar(planejamento: Planejamento) -> dict[str, Any]:
    servico = planejamento.fechamento
    return {
        "compromissos": [
            {
                **vars(item),
                "valor_centavos": _centavos(item.valor_centavos),
            }
            for item in planejamento.compromissos
        ],
        "parcelamentos": [
            {
                **vars(item),
                "valor_parcela_centavos": _centavos(
                    item.valor_parcela_centavos
                ),
            }
            for item in planejamento.parcelamentos
        ],
        "entradas": [
            {
                "descricao": item.descricao,
                "valor_centavos": _centavos(item.valor_centavos),
                "data": item.data.isoformat(),
            }
            for item in planejamento.entradas
        ],
        "proximo_mes": servico.proximo_mes.isoformat(),
        "envelopes": [
            {**asdict(item), "politica_sobra": item.politica_sobra.value}
            for item in servico.envelopes
        ],
        "chaves": servico.chaves_envelopes,
        "movimentos": [
            {
                **asdict(item),
                "tipo": item.tipo.value,
                "data": item.data.isoformat(),
            }
            for item in servico.movimentos
        ],
        "fechamentos": [asdict(item) for item in servico.listar_fechamentos()],
    }


def _restaurar_fechamento(dados: dict[str, Any]) -> Fechamento:
    envelopes = tuple(
        FechamentoEnvelope(
            Envelope(item["nome"], item["percentual"]),
            _centavos(item["recebido"]),
            _centavos(item["gasto"]),
            _centavos(item["saldo_final"]),
        )
        for item in dados["envelopes"]
    )
    fechamento = Fechamento.restaurar(
        dados["ano"],
        dados["mes"],
        _centavos(dados["total_entradas"]),
        _centavos(dados["total_compromissos"]),
        envelopes,
        dados["conciliacao"]["total_real"],
    )
    if (
        fechamento.sobra != dados["sobra"]
        or fechamento.conciliacao.total_esperado
        != dados["conciliacao"]["total_esperado"]
    ):
        raise ValueError("Totais inconsistentes no fechamento armazenado.")
    return fechamento


def _desserializar(dados: dict[str, Any]) -> Planejamento:
    envelopes = [
        Envelope(
            **{**item, "politica_sobra": PoliticaSobra(item["politica_sobra"])}
        )
        for item in dados["envelopes"]
    ]
    movimentos = [
        Movimento(
            **{
                **item,
                "tipo": TipoMovimento(item["tipo"]),
                "data": date.fromisoformat(item["data"]),
            }
        )
        for item in dados["movimentos"]
    ]
    servico = FechamentoMensal.restaurar(
        date.fromisoformat(dados["proximo_mes"]),
        envelopes,
        dados["chaves"],
        movimentos,
        [_restaurar_fechamento(item) for item in dados["fechamentos"]],
    )
    return Planejamento(
        servico,
        [
            Entrada(
                item["descricao"],
                item["valor_centavos"],
                date.fromisoformat(item["data"]),
            )
            for item in dados["entradas"]
        ],
        [
            Compromisso(
                **{**item, "valor_centavos": _centavos(item["valor_centavos"])}
            )
            for item in dados["compromissos"]
        ],
        [
            Parcelamento(
                **{
                    **item,
                    "valor_parcela_centavos": _centavos(
                        item["valor_parcela_centavos"]
                    ),
                }
            )
            for item in dados["parcelamentos"]
        ],
    )


class ArmazenamentoSQLite:
    VERSAO = 1

    def __init__(self, caminho: Path) -> None:
        self._caminho = caminho
        with closing(sqlite3.connect(caminho)) as conexao, conexao:
            conexao.execute("BEGIN IMMEDIATE")
            versao = conexao.execute("PRAGMA user_version").fetchone()[0]
            if versao == 0:
                conexao.execute(
                    """
                    CREATE TABLE planejamento (
                        id INTEGER PRIMARY KEY CHECK (id = 1),
                        revisao INTEGER NOT NULL CHECK (revisao > 0),
                        dados TEXT NOT NULL CHECK (json_valid(dados))
                    ) STRICT
                    """
                )
                conexao.execute("PRAGMA user_version = 1")
            elif versao != self.VERSAO:
                raise ValueError(f"Esquema incompatível: versão {versao}.")

    def carregar(self) -> tuple[Planejamento | None, int]:
        with closing(sqlite3.connect(self._caminho)) as conexao:
            linha = conexao.execute(
                "SELECT revisao, dados FROM planejamento WHERE id = 1"
            ).fetchone()
        if linha is None:
            return None, 0
        revisao, dados = linha
        return _desserializar(json.loads(dados)), revisao

    def salvar(self, planejamento: Planejamento, revisao: int) -> int:
        dados = _serializar(planejamento)
        conteudo = json.dumps(dados, ensure_ascii=False, allow_nan=False)
        with closing(sqlite3.connect(self._caminho)) as conexao, conexao:
            conexao.execute("BEGIN IMMEDIATE")
            anterior = conexao.execute(
                "SELECT revisao, dados FROM planejamento WHERE id = 1"
            ).fetchone()
            revisao_atual = anterior[0] if anterior else 0
            if revisao != revisao_atual:
                raise ConflitoDeRevisao("Recarregue antes de salvar.")
            if anterior:
                self._verificar_historico(
                    json.loads(anterior[1]), json.loads(conteudo)
                )
            conexao.execute(
                """
                INSERT INTO planejamento (id, revisao, dados) VALUES (1, ?, ?)
                ON CONFLICT(id) DO UPDATE SET revisao = ?, dados = ?
                """,
                (revisao + 1, conteudo, revisao + 1, conteudo),
            )
        return revisao + 1

    @staticmethod
    def _verificar_historico(
        anterior: dict[str, Any], atual: dict[str, Any]
    ) -> None:
        fechados = anterior["fechamentos"]
        movimentos = anterior["movimentos"]
        if (
            (fechados and atual["fechamentos"][-len(fechados):] != fechados)
            or atual["movimentos"][:len(movimentos)] != movimentos
        ):
            raise ValueError("O histórico gravado não pode ser alterado.")
        if fechados:
            ultimo = fechados[0]
            limite = (ultimo["ano"], ultimo["mes"])
            for item in atual["movimentos"][len(movimentos):]:
                data = date.fromisoformat(item["data"])
                if (data.year, data.month) <= limite:
                    raise ValueError("Movimento novo em mês já fechado.")

    def criar_copia(self, destino: Path) -> None:
        """Cria uma cópia consistente sem substituir um arquivo existente."""
        with TemporaryDirectory(dir=destino.parent) as pasta:
            temporario = Path(pasta) / "backup.sqlite3"
            with (
                closing(sqlite3.connect(self._caminho)) as origem,
                closing(sqlite3.connect(temporario)) as copia,
            ):
                origem.backup(copia)
                resultado = copia.execute("PRAGMA quick_check").fetchall()
                if resultado != [("ok",)]:
                    raise ValueError("A cópia falhou na verificação.")
            destino.hardlink_to(temporario)
