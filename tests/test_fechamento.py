import unittest
from dataclasses import FrozenInstanceError
from datetime import date

from organizador.calculo_mensal import gerar_resumo_mensal
from organizador.compromisso import Compromisso
from organizador.entrada import Entrada
from organizador.envelope import Envelope
from organizador.fechamento import Conciliacao, FechamentoMensal
from organizador.movimento import TipoMovimento


class TestFechamentoMensal(unittest.TestCase):
    def setUp(self) -> None:
        self.envelopes = [Envelope("Reserva", 60), Envelope("Lazer", 40)]
        self.servico = FechamentoMensal(
            date(2026, 12, 1),
            self.envelopes,
            {"Reserva": 1000, "Lazer": 200},
        )
        self.entrada = Entrada("Extra", 500, date(2026, 12, 1))
        self.compromisso = Compromisso("Conta", 100, 1, 2026, 12, 2026, 12)
        self.dezembro = gerar_resumo_mensal(
            [self.entrada], [self.compromisso], [], 2026, 12
        )

    def test_identifica_estouro_e_exige_cobertura_explicita(self) -> None:
        gastos = {"Lazer": 300}
        self.assertEqual(
            self.servico.identificar_estouros(gastos), {"Lazer": 100}
        )
        antes = self.servico.movimentos

        with self.assertRaisesRegex(ValueError, "cobertura para Lazer"):
            self.servico.fechar(self.dezembro, gastos, 1300)

        self.assertEqual(self.servico.movimentos, antes)
        self.assertIsNone(self.servico.consultar(2026, 12))

    def test_cobertura_preserva_o_dinheiro_reservado_ao_gasto_da_origem(
        self,
    ) -> None:
        antes = self.servico.movimentos
        with self.assertRaisesRegex(ValueError, "Cobertura insuficiente"):
            self.servico.fechar(
                self.dezembro,
                {"Lazer": 300, "Reserva": 950},
                0,
                coberturas={"Lazer": "Reserva"},
            )

        self.assertEqual(self.servico.movimentos, antes)
        self.assertIsNone(self.servico.consultar(2026, 12))

    def test_aplica_cobertura_gastos_e_distribuicao(self) -> None:
        fechamento = self.servico.fechar(
            self.dezembro, {"Lazer": 300}, 1299,
            coberturas={"Lazer": "Reserva"},
        )
        reserva, lazer = fechamento.envelopes
        self.assertEqual((reserva.recebido, reserva.saldo_final), (240, 1140))
        self.assertEqual((lazer.recebido, lazer.gasto), (160, 300))
        self.assertEqual(lazer.saldo_final, 160)
        cobertura, gasto, *distribuicoes = self.servico.movimentos[2:]
        self.assertIs(cobertura.tipo, TipoMovimento.TRANSFERENCIA)
        self.assertEqual(
            (cobertura.origem, cobertura.destino, cobertura.valor_centavos),
            ("Reserva", "Lazer", 100),
        )
        self.assertIs(gasto.tipo, TipoMovimento.GASTO)
        self.assertEqual(sum(m.valor_centavos for m in distribuicoes), 400)
        self.assertEqual(fechamento.conciliacao.total_esperado, 1300)
        self.assertEqual(fechamento.conciliacao.total_real, 1299)
        self.assertEqual(fechamento.conciliacao.diferenca, -1)

    def test_fechamento_em_ordem_e_rejeicao_de_mes_ja_fechado(self) -> None:
        janeiro = gerar_resumo_mensal([], [], [], 2027, 1)
        with self.assertRaisesRegex(ValueError, "12/2026"):
            self.servico.fechar(janeiro, {}, 1200)

        dezembro = self.servico.fechar(self.dezembro, {}, 1600)
        with self.assertRaisesRegex(ValueError, "01/2027"):
            self.servico.fechar(self.dezembro, {}, 1600)
        self.assertEqual(
            self.servico.fechar(janeiro, {}, 1600).conciliacao.diferenca, 0
        )
        self.assertIs(self.servico.consultar(2026, 12), dezembro)

    def test_fechamento_nao_muda_com_dados_futuros(self) -> None:
        dezembro = self.servico.fechar(self.dezembro, {}, 1600)
        self.entrada.valor_centavos = 800
        self.dezembro.resultado.total_compromissos = 200
        self.servico.atualizar_envelopes(
            [Envelope("Reserva", 30), Envelope("Lazer", 70)]
        )
        janeiro = gerar_resumo_mensal([], [], [], 2027, 1)
        self.servico.fechar(janeiro, {"Lazer": 20}, 1580)

        self.assertEqual(dezembro.total_entradas, 500)
        self.assertEqual(dezembro.total_compromissos, 100)
        self.assertEqual(dezembro.envelopes[0].percentual, 60)
        self.assertEqual(dezembro.envelopes[1].saldo_final, 360)
        self.assertEqual(dezembro.conciliacao.total_esperado, 1600)
        with self.assertRaises(FrozenInstanceError):
            dezembro.envelopes[0].saldo_final = 0

    def test_transferencias_confirmadas_conservam_total(self) -> None:
        fechamento = self.servico.fechar(
            self.dezembro, {}, 1600,
            transferencias=[("Reserva", "Lazer", 50)],
        )
        self.assertEqual(fechamento.envelopes[0].saldo_final, 1190)
        self.assertEqual(fechamento.envelopes[1].saldo_final, 410)
        self.assertEqual(fechamento.conciliacao.total_esperado, 1600)

    def test_sobra_do_mes_so_financia_transferencia_no_proximo(self) -> None:
        servico = FechamentoMensal(
            date(2026, 12, 1),
            [Envelope("A", 50), Envelope("B", 50)],
            {"A": 0, "B": 0},
        )
        dezembro = gerar_resumo_mensal(
            [Entrada("Extra", 100, date(2026, 12, 1))], [], [], 2026, 12
        )
        transferencias = [("B", "A", 50)]
        antes = servico.movimentos

        with self.assertRaisesRegex(ValueError, "Saldo insuficiente"):
            servico.fechar(dezembro, {}, 100, transferencias=transferencias)
        self.assertEqual(servico.movimentos, antes)
        self.assertIsNone(servico.consultar(2026, 12))

        fechado_dezembro = servico.fechar(dezembro, {}, 100)
        self.assertEqual(
            tuple(item.saldo_final for item in fechado_dezembro.envelopes),
            (50, 50),
        )

        janeiro = gerar_resumo_mensal([], [], [], 2027, 1)
        fechado_janeiro = servico.fechar(
            janeiro, {}, 100, transferencias=transferencias
        )
        self.assertEqual(
            tuple(item.saldo_final for item in fechado_janeiro.envelopes),
            (100, 0),
        )
        self.assertIs(servico.consultar(2026, 12), fechado_dezembro)

    def test_rejeita_encadeamento_sem_registrar_movimentos(self) -> None:
        antes = self.servico.movimentos
        with self.assertRaisesRegex(ValueError, "repassada"):
            self.servico.fechar(
                self.dezembro, {}, 1600,
                transferencias=[
                    ("Reserva", "Lazer", 100),
                    ("Lazer", "Reserva", 250),
                ],
            )
        self.assertEqual(self.servico.movimentos, antes)
        self.assertIsNone(self.servico.consultar(2026, 12))

    def test_total_real_invalido_permite_nova_tentativa(self) -> None:
        antes = self.servico.movimentos
        with self.assertRaises(TypeError):
            self.servico.fechar(self.dezembro, {"Lazer": 100}, 1500.0)

        self.assertEqual(self.servico.movimentos, antes)
        self.assertIsNone(self.servico.consultar(2026, 12))
        fechamento = self.servico.fechar(self.dezembro, {"Lazer": 100}, 1501)
        self.assertEqual(fechamento.conciliacao.diferenca, 1)

    def test_previsao_disponibiliza_diferenca_sem_confirmar(self) -> None:
        antes = self.servico.movimentos
        previsao = self.servico.prever(self.dezembro, {}, 1500)

        self.assertEqual(previsao.conciliacao.diferenca, -100)
        self.assertEqual(self.servico.movimentos, antes)
        self.assertIsNone(self.servico.consultar(2026, 12))
        confirmado = self.servico.fechar(self.dezembro, {}, 1500)
        self.assertEqual(confirmado, previsao)

    def test_deficit_fica_no_resumo_sem_baixar_saldos(self) -> None:
        resumo = gerar_resumo_mensal([], [self.compromisso], [], 2026, 12)
        fechamento = self.servico.fechar(resumo, {}, 1200)
        self.assertEqual(fechamento.sobra, -100)
        self.assertEqual(fechamento.conciliacao.total_esperado, 1200)
        self.assertEqual(len(self.servico.movimentos), 2)


class TestConciliacao(unittest.TestCase):
    def test_diferenca_em_centavos_exatos(self) -> None:
        for real, diferenca in ((999, -1), (1000, 0), (1001, 1)):
            with self.subTest(real=real):
                self.assertEqual(Conciliacao(1000, real).diferenca, diferenca)

    def test_total_real_negativo(self) -> None:
        with self.assertRaises(ValueError):
            Conciliacao(1000, -1)
