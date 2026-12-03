
import unittest
from datetime import date

from organizador.calculo_mensal import (
    calcular_mes,
    total_compromissos_mes,
)
from organizador.compromisso import Compromisso
from organizador.entrada import Entrada
from organizador.parcelamento import Parcelamento


class TestCalculoMensal(unittest.TestCase):
    def setUp(self) -> None:
        self.entradas = [
            Entrada("Salário", 120000, date(2026, 12, 5)),
            Entrada("Extra", 30000, date(2026, 12, 15)),
        ]

        self.compromissos = [
            Compromisso("Aluguel", 60000, 5, 2026, 1, 2027, 12),
            Compromisso("Internet", 4000, 10, 2026, 1, 2027, 12),
        ]

        self.parcelamentos = [
            Parcelamento("Notebook", 15000, 3, 2026, 11),
            Parcelamento("Telemóvel", 5000, 6, 2026, 10),
        ]

    def test_total_compromissos_recorrentes(self) -> None:
        total = total_compromissos_mes(
            self.compromissos, [], 2026, 12
        )
        self.assertEqual(total, 64000)

    def test_total_parcelamentos(self) -> None:
        total = total_compromissos_mes(
            [], self.parcelamentos, 2026, 12
        )
        self.assertEqual(total, 20000)

    def test_total_compromissos_mes(self) -> None:
        total = total_compromissos_mes(
            self.compromissos,
            self.parcelamentos,
            2026,
            12,
        )
        self.assertEqual(total, 84000)

    def test_superavit(self) -> None:
        resultado = calcular_mes(
            self.entradas,
            self.compromissos,
            self.parcelamentos,
            2026,
            12,
        )

        self.assertEqual(resultado.total_entradas, 150000)
        self.assertEqual(resultado.total_compromissos, 84000)
        self.assertEqual(resultado.sobra, 66000)
        self.assertFalse(resultado.deficit)
        self.assertEqual(resultado.disponivel_distribuicao, 66000)

    def test_equilibrio(self) -> None:
        entradas = [
            Entrada("Salário", 84000, date(2026, 12, 5))
        ]

        resultado = calcular_mes(
            entradas,
            self.compromissos,
            self.parcelamentos,
            2026,
            12,
        )

        self.assertEqual(resultado.sobra, 0)
        self.assertFalse(resultado.deficit)
        self.assertEqual(resultado.disponivel_distribuicao, 0)

    def test_deficit(self) -> None:
        entradas = [
            Entrada("Salário", 50000, date(2026, 12, 5))
        ]

        resultado = calcular_mes(
            entradas,
            self.compromissos,
            self.parcelamentos,
            2026,
            12,
        )

        self.assertEqual(resultado.sobra, -34000)
        self.assertTrue(resultado.deficit)
        self.assertEqual(resultado.disponivel_distribuicao, 0)

    def test_mes_vazio(self) -> None:
        resultado = calcular_mes([], [], [], 2026, 12)

        self.assertEqual(resultado.total_entradas, 0)
        self.assertEqual(resultado.total_compromissos, 0)
        self.assertEqual(resultado.sobra, 0)
        self.assertFalse(resultado.deficit)
        self.assertEqual(resultado.disponivel_distribuicao, 0)

    def test_sem_entradas(self) -> None:
        resultado = calcular_mes(
            [],
            self.compromissos,
            self.parcelamentos,
            2026,
            12,
        )

        self.assertEqual(resultado.sobra, -84000)
        self.assertTrue(resultado.deficit)
        self.assertEqual(resultado.disponivel_distribuicao, 0)

    def test_fora_do_periodo(self) -> None:
        resultado = calcular_mes(
            self.entradas,
            self.compromissos,
            self.parcelamentos,
            2028,
            1,
        )

        self.assertEqual(resultado.total_entradas, 0)
        self.assertEqual(resultado.total_compromissos, 0)
        self.assertEqual(resultado.sobra, 0)

    def test_periodo_invalido(self) -> None:
        with self.assertRaises(ValueError):
            calcular_mes([], [], [], 2026, 13)

        with self.assertRaises(ValueError):
            total_compromissos_mes([], [], 2026, 0)

        with self.assertRaises(TypeError):
            total_compromissos_mes([], [], 2026, True)


if __name__ == "__main__":
    unittest.main()
