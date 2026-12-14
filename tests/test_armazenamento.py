import sqlite3
import unittest
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from organizador.armazenamento import (
    ArmazenamentoSQLite,
    ConflitoDeRevisao,
    Planejamento,
)
from organizador.calculo_mensal import gerar_resumo_mensal
from organizador.compromisso import Compromisso
from organizador.entrada import Entrada
from organizador.envelope import Envelope, PoliticaSobra
from organizador.fechamento import FechamentoMensal
from organizador.movimento import Movimento, TipoMovimento
from organizador.parcelamento import Parcelamento


class TestArmazenamentoSQLite(unittest.TestCase):
    def setUp(self) -> None:
        pasta = self.enterContext(TemporaryDirectory())
        self.caminho = Path(pasta) / "planejamento.sqlite3"
        self.banco = ArmazenamentoSQLite(self.caminho)
        self.planejamento = Planejamento(
            FechamentoMensal(
                date(2026, 12, 1),
                [
                    Envelope("Reserva", 60),
                    Envelope("Lazer", 40, PoliticaSobra.MOVER, "Reserva"),
                ],
                {"Reserva": 600, "Lazer": 400},
            ),
            [Entrada("Renda", 1000, date(2026, 12, 1))],
            [Compromisso("Conta", 90, 1, 2026, 1, 2027, 12)],
            [Parcelamento("Parcela", 10, 2, 2026, 12)],
        )

    def _fechar_dezembro(self) -> None:
        dados = self.planejamento
        resumo = gerar_resumo_mensal(
            dados.entradas, dados.compromissos, dados.parcelamentos, 2026, 12
        )
        dados.fechamento.fechar(
            resumo, {"Lazer": 200}, 1700,
            transferencias=[("Reserva", "Lazer", 50)],
        )

    def test_banco_novo_sem_planejamento(self) -> None:
        self.assertEqual(self.banco.carregar(), (None, 0))

    def test_restauracao_apos_reabrir_preserva_dados_e_historico(self) -> None:
        self._fechar_dezembro()
        dados = self.planejamento
        dados.fechamento.renomear_envelope("Reserva", "Emergências")
        self.assertEqual(self.banco.salvar(dados, 0), 1)

        restaurado, revisao = ArmazenamentoSQLite(self.caminho).carregar()
        self.assertEqual(revisao, 1)
        self.assertIsNotNone(restaurado)
        assert restaurado is not None
        self.assertEqual(vars(restaurado.entradas[0]), vars(dados.entradas[0]))
        self.assertEqual(
            vars(restaurado.compromissos[0]), vars(dados.compromissos[0])
        )
        self.assertEqual(
            vars(restaurado.parcelamentos[0]), vars(dados.parcelamentos[0])
        )
        servico = restaurado.fechamento
        self.assertEqual(servico.envelopes, dados.fechamento.envelopes)
        self.assertEqual(servico.movimentos, dados.fechamento.movimentos)
        self.assertEqual(
            servico.listar_fechamentos(), dados.fechamento.listar_fechamentos()
        )
        self.assertEqual(servico.proximo_mes, date(2027, 1, 1))
        janeiro = gerar_resumo_mensal([], [], [], 2027, 1)
        servico.fechar(janeiro, {"Emergências": 50}, 1650)
        self.assertEqual(self.banco.salvar(restaurado, revisao), 2)
        carregado, revisao = self.banco.carregar()
        assert carregado is not None
        self.assertEqual(revisao, 2)
        self.assertEqual(len(carregado.fechamento.listar_fechamentos()), 2)

    def test_falha_sql_reverte_estado_anterior(self) -> None:
        revisao = self.banco.salvar(self.planejamento, 0)
        self._fechar_dezembro()
        with closing(sqlite3.connect(self.caminho)) as conexao, conexao:
            conexao.execute(
                """
                CREATE TRIGGER simular_falha AFTER UPDATE ON planejamento
                BEGIN SELECT RAISE(ABORT, 'falha simulada'); END
                """
            )

        with self.assertRaisesRegex(sqlite3.IntegrityError, "falha simulada"):
            self.banco.salvar(self.planejamento, revisao)

        restaurado, revisao_atual = self.banco.carregar()
        assert restaurado is not None
        self.assertEqual(revisao_atual, revisao)
        self.assertEqual(restaurado.fechamento.listar_fechamentos(), ())
        self.assertEqual(len(restaurado.fechamento.movimentos), 2)

    def test_revisao_antiga_nao_sobrescreve_gravacao(self) -> None:
        primeira = self.banco.salvar(self.planejamento, 0)
        outro_banco = ArmazenamentoSQLite(self.caminho)
        antiga, revisao_antiga = outro_banco.carregar()
        assert antiga is not None
        self._fechar_dezembro()
        self.assertEqual(self.banco.salvar(self.planejamento, primeira), 2)
        with self.assertRaises(ConflitoDeRevisao):
            outro_banco.salvar(antiga, revisao_antiga)
        self.assertEqual(outro_banco.carregar()[1], 2)

    def test_revisao_atual_nao_pode_apagar_historico(self) -> None:
        self._fechar_dezembro()
        revisao = self.banco.salvar(self.planejamento, 0)
        self.planejamento.fechamento = FechamentoMensal(
            date(2026, 12, 1), self.planejamento.fechamento.envelopes, {}
        )
        with self.assertRaisesRegex(ValueError, "histórico gravado"):
            self.banco.salvar(self.planejamento, revisao)
        self.assertEqual(self.banco.carregar()[1], revisao)

    def test_copia_reabre_em_outro_arquivo_e_nao_sobrescreve(self) -> None:
        self._fechar_dezembro()
        self.banco.salvar(self.planejamento, 0)
        destino = self.caminho.with_name("copia.sqlite3")
        self.banco.criar_copia(destino)
        copia, revisao = ArmazenamentoSQLite(destino).carregar()
        assert copia is not None
        self.assertEqual(revisao, 1)
        self.assertEqual(
            copia.fechamento.listar_fechamentos(),
            self.planejamento.fechamento.listar_fechamentos(),
        )
        with self.assertRaises(FileExistsError):
            self.banco.criar_copia(destino)

    def _acrescentar_movimento(self, movimento: Movimento) -> None:
        servico = self.planejamento.fechamento
        self.planejamento.fechamento = FechamentoMensal.restaurar(
            servico.proximo_mes,
            servico.envelopes,
            servico.chaves_envelopes,
            (*servico.movimentos, movimento),
            servico.listar_fechamentos(),
        )

    def test_movimentos_retroativos_nao_alteram_mes_fechado(self) -> None:
        self._fechar_dezembro()
        original = self.planejamento.fechamento
        revisao = self.banco.salvar(self.planejamento, 0)
        dia_fechado = date(2026, 12, 15)
        casos = (
            Movimento(TipoMovimento.GASTO, 100, dia_fechado, "Reserva"),
            Movimento(
                TipoMovimento.TRANSFERENCIA, 100, dia_fechado,
                "Reserva", "Lazer",
            ),
            Movimento(
                TipoMovimento.DIVISAO_SOBRA, 100, dia_fechado, destino="Lazer"
            ),
        )
        for movimento in casos:
            with self.subTest(tipo=movimento.tipo):
                self.planejamento.fechamento = original
                self._acrescentar_movimento(movimento)
                with self.assertRaisesRegex(ValueError, "mês já fechado"):
                    self.banco.salvar(self.planejamento, revisao)

        dados, revisao_atual = ArmazenamentoSQLite(self.caminho).carregar()
        assert dados is not None
        self.assertEqual(revisao_atual, revisao)
        self.assertEqual(dados.fechamento.movimentos, original.movimentos)
        self.assertEqual(
            dados.fechamento.listar_fechamentos(),
            original.listar_fechamentos(),
        )
        janeiro = gerar_resumo_mensal([], [], [], 2027, 1)
        self.assertEqual(
            dados.fechamento.prever(janeiro, {}, 1700),
            original.prever(janeiro, {}, 1700),
        )

    def test_movimento_em_mes_aberto_e_aceito(self) -> None:
        self._fechar_dezembro()
        revisao = self.banco.salvar(self.planejamento, 0)
        movimento = Movimento(
            TipoMovimento.GASTO, 100, date(2027, 1, 15), "Reserva"
        )
        self._acrescentar_movimento(movimento)

        nova_revisao = self.banco.salvar(self.planejamento, revisao)
        dados, revisao_atual = self.banco.carregar()
        assert dados is not None
        self.assertEqual(revisao_atual, nova_revisao)
        self.assertEqual(dados.fechamento.movimentos[-1], movimento)

    def test_versao_desconhecida_nao_e_alterada(self) -> None:
        with closing(sqlite3.connect(self.caminho)) as conexao, conexao:
            conexao.execute("PRAGMA user_version = 99")
        with self.assertRaisesRegex(ValueError, "99"):
            ArmazenamentoSQLite(self.caminho)
        with closing(sqlite3.connect(self.caminho)) as conexao:
            self.assertEqual(
                conexao.execute("PRAGMA user_version").fetchone(), (99,)
            )

    def test_centavos_fracionarios_nao_sao_gravados(self) -> None:
        self.planejamento.compromissos[0].valor_centavos = 1.5
        with self.assertRaises(TypeError):
            self.banco.salvar(self.planejamento, 0)
        self.assertEqual(self.banco.carregar(), (None, 0))
