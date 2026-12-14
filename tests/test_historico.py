import unittest
from dataclasses import FrozenInstanceError
from datetime import date

from organizador.calculo_mensal import gerar_resumo_mensal
from organizador.entrada import Entrada
from organizador.envelope import Envelope, PoliticaSobra
from organizador.fechamento import FechamentoMensal


class TestHistoricoFechamentos(unittest.TestCase):
    def setUp(self) -> None:
        self.servico = FechamentoMensal(
            date(2026, 12, 1),
            [
                Envelope("Reserva", 60),
                Envelope("Lazer", 40, PoliticaSobra.MOVER, "Reserva"),
            ],
            {"Reserva": 300, "Lazer": 200},
        )

    def test_lista_confirmados_do_mais_recente(self) -> None:
        dezembro = gerar_resumo_mensal([], [], [], 2026, 12)
        janeiro = gerar_resumo_mensal([], [], [], 2027, 1)
        self.assertEqual(self.servico.listar_fechamentos(), ())
        self.assertIsNone(self.servico.consultar(2026, 12))

        self.servico.prever(dezembro, {}, 500)
        self.assertEqual(self.servico.listar_fechamentos(), ())
        fechado_dezembro = self.servico.fechar(dezembro, {}, 500)
        fechado_janeiro = self.servico.fechar(janeiro, {}, 500)

        self.assertEqual(
            self.servico.listar_fechamentos(),
            (fechado_janeiro, fechado_dezembro),
        )
        self.assertIs(self.servico.consultar(2026, 12), fechado_dezembro)
        self.assertIsNone(self.servico.consultar(2027, 2))

    def test_renomear_e_mudar_percentual_preserva_fechamento_passado(
        self,
    ) -> None:
        entrada = Entrada("Extra", 100, date(2026, 12, 10))
        dezembro = gerar_resumo_mensal([entrada], [], [], 2026, 12)
        anterior = self.servico.fechar(dezembro, {"Lazer": 50}, 549)
        movimentos_anteriores = self.servico.movimentos

        self.servico.renomear_envelope("Reserva", " Emergências ")
        self.assertEqual(self.servico.movimentos, movimentos_anteriores)
        self.servico.atualizar_envelopes([
            Envelope("Emergências", 25),
            Envelope("Lazer", 75, PoliticaSobra.MOVER, "Emergências"),
        ])
        janeiro = gerar_resumo_mensal(
            [Entrada("Extra", 100, date(2027, 1, 5))], [], [], 2027, 1
        )
        novo = self.servico.fechar(
            janeiro,
            {"Emergências": 10, "Lazer": 200},
            440,
            coberturas={"Lazer": "Emergências"},
            transferencias=[("Emergências", "Lazer", 7)],
        )

        antigo = self.servico.consultar(2026, 12)
        self.assertIs(antigo, anterior)
        self.assertEqual(anterior.total_entradas, 100)
        self.assertEqual(anterior.sobra, 100)
        self.assertEqual(anterior.conciliacao.diferenca, -1)
        reserva = anterior.envelopes[0]
        self.assertEqual((reserva.nome, reserva.percentual), ("Reserva", 60))
        self.assertEqual((reserva.recebido, reserva.saldo_final), (60, 360))
        envelope_novo = novo.envelopes[0]
        self.assertEqual(
            (envelope_novo.nome, envelope_novo.percentual), ("Emergências", 25)
        )
        self.assertEqual(
            tuple(envelope.saldo_final for envelope in novo.envelopes),
            (358, 82),
        )
        with self.assertRaises(FrozenInstanceError):
            reserva.nome = "Outro nome"

    def test_recusa_renomeacoes_invalidas(self) -> None:
        for origem, destino in (
            ("Reserva", "Lazer"),
            ("Reserva", " "),
            ("Inexistente", "Novo"),
        ):
            with self.subTest(origem=origem, destino=destino):
                with self.assertRaises(ValueError):
                    self.servico.renomear_envelope(origem, destino)

        self.assertEqual(
            self.servico.identificar_estouros({"Reserva": 301}), {"Reserva": 1}
        )
