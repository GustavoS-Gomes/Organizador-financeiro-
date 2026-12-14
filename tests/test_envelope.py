import unittest
from datetime import date

from organizador.envelope import Envelope, PoliticaSobra, validar_envelopes
from organizador.movimento import RegistroMovimentos, TipoMovimento


class TestEnvelope(unittest.TestCase):
    def test_configuracao_com_destino(self) -> None:
        reserva = Envelope("Reserva", 60)
        lazer = Envelope(" Lazer ", 40, PoliticaSobra.MOVER, "Reserva")

        validar_envelopes([reserva, lazer])

        self.assertEqual(lazer.nome, "Lazer")
        self.assertEqual(lazer.destino_sobra, "Reserva")
        self.assertIs(reserva.politica_sobra, PoliticaSobra.MANTER)

    def test_configuracoes_invalidas(self) -> None:
        for argumentos in (
            (" ", 100),
            ("Reserva", -1),
            ("Reserva", 101),
            ("Reserva", 100, PoliticaSobra.MOVER),
            ("Reserva", 100, PoliticaSobra.MOVER, "Reserva"),
            ("Reserva", 100, PoliticaSobra.MANTER, "Lazer"),
        ):
            with self.subTest(argumentos=argumentos):
                with self.assertRaises(ValueError):
                    Envelope(*argumentos)

    def test_tipos_invalidos(self) -> None:
        for argumentos in (
            (None, 100),
            ("Reserva", True),
            ("Reserva", 100.0),
            ("Reserva", 100, "manter"),
            ("Reserva", 100, PoliticaSobra.MOVER, 123),
        ):
            with self.subTest(argumentos=argumentos):
                with self.assertRaises(TypeError):
                    Envelope(*argumentos)

    def test_validacao_do_conjunto(self) -> None:
        for envelopes in (
            [],
            [Envelope("Reserva", 99)],
            [Envelope("Reserva", 60), Envelope("Lazer", 50)],
            [Envelope("Reserva", 50), Envelope("Reserva", 50)],
            [Envelope("Reserva", 100, PoliticaSobra.MOVER, "Inexistente")],
        ):
            with self.subTest(envelopes=envelopes):
                with self.assertRaises(ValueError):
                    validar_envelopes(envelopes)

    def test_saldo_inicial_inteiro_ou_zero(self) -> None:
        inicio = date(2026, 12, 1)
        registro = RegistroMovimentos(
            [Envelope("Reserva", 100), Envelope("Lazer", 0)]
        )

        movimento = registro.registrar_saldo_inicial("Reserva", 12501, inicio)
        registro.registrar_saldo_inicial("Lazer", 0, inicio)

        self.assertIs(movimento.tipo, TipoMovimento.SALDO_INICIAL)
        self.assertEqual(registro.saldo("Reserva", inicio), 12501)
        self.assertEqual(registro.saldo("Lazer", inicio), 0)

    def test_saldo_inicial_invalido_nao_altera_historico(self) -> None:
        inicio = date(2026, 12, 1)
        registro = RegistroMovimentos([Envelope("Reserva", 100)])

        casos = ((-1, ValueError), (0.5, TypeError), (True, TypeError))
        for valor, erro in casos:
            with self.subTest(valor=valor):
                with self.assertRaises(erro):
                    registro.registrar_saldo_inicial("Reserva", valor, inicio)
        with self.assertRaises(ValueError):
            registro.registrar_saldo_inicial("Inexistente", 100, inicio)
        self.assertEqual(registro.movimentos, ())
        self.assertEqual(registro.saldo("Reserva"), 0)
