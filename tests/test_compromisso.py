
import unittest

from organizador.compromisso import Compromisso


class TestCompromisso(unittest.TestCase):
    def setUp(self):
        self.compromisso = Compromisso(
            "Internet", 4000, 10, 2026, 11, 2027, 2
        )

    def test_antes_do_inicio(self):
        self.assertFalse(
            self.compromisso.ativo_em(2026, 10)
        )

    def test_inicio_e_meio(self):
        self.assertTrue(
            self.compromisso.ativo_em(2026, 11)
        )
        self.assertTrue(
            self.compromisso.ativo_em(2026, 12)
        )

    def test_virada_de_ano(self):
        self.assertTrue(
            self.compromisso.ativo_em(2027, 1)
        )

    def test_ultimo_mes_e_depois(self):
        self.assertTrue(
            self.compromisso.ativo_em(2027, 2)
        )
        self.assertFalse(
            self.compromisso.ativo_em(2027, 3)
        )

    def test_mes_consultado_invalido(self):
        with self.assertRaises(ValueError):
            self.compromisso.ativo_em(2027, 13)

    def test_dia_vencimento_invalido(self):
        with self.assertRaises(ValueError):
            Compromisso("X", 100, 0, 2026, 1, 2026, 12)

    def test_mes_inicio_ou_fim_invalido(self):
        with self.assertRaises(ValueError):
            Compromisso("X", 100, 10, 2026, 0, 2026, 12)

        with self.assertRaises(ValueError):
            Compromisso("X", 100, 10, 2026, 1, 2026, 13)

    def test_fim_anterior_ao_inicio(self):
        with self.assertRaises(ValueError):
            Compromisso("X", 100, 10, 2027, 2, 2027, 1)


if __name__ == "__main__":
    unittest.main()
