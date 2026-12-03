
import unittest
from datetime import date, datetime

from organizador.entrada import Entrada, total_entradas_mes

entrada = Entrada("Salário", 120000, date(2026, 12, 5))

import unittest
from datetime import date, datetime

from organizador.entrada import Entrada, total_entradas_mes


class TestEntrada(unittest.TestCase):
    def setUp(self) -> None:
        self.entrada = Entrada("Salário", 120000, date(2026, 12, 5))

    def test_criacao(self) -> None:
        self.assertEqual(self.entrada.descricao, "Salário")
        self.assertEqual(self.entrada.valor_centavos, 120000)
        self.assertEqual(self.entrada.data, date(2026, 12, 5))

    def test_valor_nao_positivo(self) -> None:
        for valor in (0, -5000):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    Entrada("Salário", valor, date(2026, 12, 5))

    def test_valor_tipo_invalido(self) -> None:
        for valor in (1200.50, "120000", True):
            with self.subTest(valor=valor):
                with self.assertRaises(TypeError):
                    Entrada("Salário", valor, date(2026, 12, 5))

    def test_descricao_invalida(self) -> None:
        for descricao in ("", "   "):
            with self.subTest(descricao=descricao):
                with self.assertRaises(ValueError):
                    Entrada(descricao, 100, date(2026, 12, 5))

        with self.assertRaises(TypeError):
            Entrada(None, 100, date(2026, 12, 5))

    def test_data_invalida(self) -> None:
        for data in ("2026-12-05", datetime(2026, 12, 5)):
            with self.subTest(data=data):
                with self.assertRaises(TypeError):
                    Entrada("Salário", 100, data)

    def test_pertence_ao_mes(self) -> None:
        self.assertTrue(self.entrada.pertence_ao_mes(2026, 12))
        self.assertFalse(self.entrada.pertence_ao_mes(2026, 11))
        self.assertFalse(self.entrada.pertence_ao_mes(2027, 12))

    def test_periodo_invalido(self) -> None:
        for ano, mes in ((2026, 0), (2026, 13), (0, 12)):
            with self.subTest(ano=ano, mes=mes):
                with self.assertRaises(ValueError):
                    self.entrada.pertence_ao_mes(ano, mes)

        with self.assertRaises(TypeError):
            self.entrada.pertence_ao_mes(2026, True)

    def test_total_multiplas_entradas(self) -> None:
        entradas = [
            self.entrada,
            Entrada("Extra", 15000, date(2026, 12, 12)),
            Entrada("Comissão", 8000, date(2026, 12, 20)),
            Entrada("Salário", 130000, date(2027, 1, 5)),
            Entrada("Salário", 110000, date(2025, 12, 5)),
        ]

        self.assertEqual(total_entradas_mes(entradas, 2026, 12), 143000)
        self.assertEqual(total_entradas_mes(entradas, 2027, 1), 130000)
        self.assertEqual(total_entradas_mes(entradas, 2025, 12), 110000)

    def test_total_sem_entradas_no_mes(self) -> None:
        self.assertEqual(total_entradas_mes([self.entrada], 2026, 11), 0)

    def test_total_lista_vazia(self) -> None:
        self.assertEqual(total_entradas_mes([], 2026, 12), 0)

    def test_total_periodo_invalido(self) -> None:
        with self.assertRaises(ValueError):
            total_entradas_mes([], 2026, 13)

        with self.assertRaises(TypeError):
            total_entradas_mes([], 2026, True)


if __name__ == "__main__":
    unittest.main()