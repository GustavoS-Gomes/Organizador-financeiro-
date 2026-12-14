import unittest
from datetime import date

from organizador.envelope import Envelope
from organizador.movimento import RegistroMovimentos, TipoMovimento


class TestRegistroMovimentos(unittest.TestCase):
    def setUp(self) -> None:
        self.registro = RegistroMovimentos(
            [Envelope("Reserva", 60), Envelope("Lazer", 40)]
        )
        self.inicio = date(2026, 12, 1)
        self.dia = date(2026, 12, 5)
        self.registro.registrar_saldo_inicial("Reserva", 1000, self.inicio)

    def test_saldo_inicial_e_saldo_por_data(self) -> None:
        self.registro.registrar_saldo_inicial("Lazer", 0, self.inicio)
        self.assertEqual(self.registro.saldo("Reserva", date(2026, 11, 30)), 0)
        self.assertEqual(self.registro.saldo("Reserva", self.inicio), 1000)
        self.assertEqual(self.registro.saldo("Lazer"), 0)
        with self.assertRaises(ValueError):
            self.registro.registrar_saldo_inicial("Lazer", 100, self.dia)
        self.assertEqual(len(self.registro.movimentos), 2)

    def test_transferencia_conserva_saldo_em_um_movimento(self) -> None:
        transferencia = self.registro.transferir(
            "Reserva", "Lazer", 300, self.dia, "Cobertura"
        )

        self.assertIs(transferencia.tipo, TipoMovimento.TRANSFERENCIA)
        self.assertEqual(transferencia.origem, "Reserva")
        self.assertEqual(transferencia.destino, "Lazer")
        self.assertEqual(transferencia.valor_centavos, 300)
        self.assertEqual(transferencia.data, self.dia)
        self.assertEqual(transferencia.motivo, "Cobertura")
        self.assertEqual(len(self.registro.movimentos), 2)
        self.assertEqual(self.registro.saldo("Reserva"), 700)
        self.assertEqual(self.registro.saldo("Lazer"), 300)
        self.assertEqual(
            self.registro.saldo("Reserva") + self.registro.saldo("Lazer"),
            1000,
        )

    def test_gasto_reduz_saldo_depois_de_receber_cobertura(self) -> None:
        with self.assertRaises(ValueError):
            self.registro.registrar_gasto("Lazer", 200, self.dia)
        self.registro.transferir("Reserva", "Lazer", 300, self.dia)
        gasto = self.registro.registrar_gasto("Lazer", 200, self.dia)

        self.assertIs(gasto.tipo, TipoMovimento.GASTO)
        self.assertIsNone(gasto.destino)
        self.assertEqual(self.registro.saldo("Lazer"), 100)
        self.assertEqual(self.registro.saldo("Reserva"), 700)
        self.assertEqual(self.registro.saldo("Lazer", self.inicio), 0)

    def test_transferencias_invalidas_nao_alteram_historico(self) -> None:
        for origem, destino, valor in (
            ("Reserva", "Reserva", 100),
            ("Reserva", "Inexistente", 100),
            ("Reserva", "Lazer", 1001),
            ("Reserva", "Lazer", 0),
        ):
            with self.subTest(origem=origem, destino=destino, valor=valor):
                with self.assertRaises(ValueError):
                    self.registro.transferir(origem, destino, valor, self.dia)
        with self.assertRaises(TypeError):
            self.registro.transferir("Reserva", "Lazer", True, self.dia)
        self.assertEqual(len(self.registro.movimentos), 1)
        self.assertEqual(self.registro.saldo("Reserva"), 1000)

    def test_gasto_retroativo_preserva_saldos_posteriores(self) -> None:
        futuro = date(2026, 12, 20)
        self.registro.registrar_gasto("Reserva", 700, futuro)

        with self.assertRaises(ValueError):
            self.registro.registrar_gasto("Reserva", 400, self.dia)
        self.registro.registrar_gasto("Reserva", 300, self.dia)

        self.assertEqual(self.registro.saldo("Reserva", self.dia), 700)
        self.assertEqual(self.registro.saldo("Reserva", futuro), 0)
