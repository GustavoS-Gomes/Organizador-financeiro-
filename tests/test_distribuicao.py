import unittest
from datetime import date

from organizador.calculo_mensal import ResultadoMensal, calcular_mes
from organizador.distribuicao import distribuir_sobra
from organizador.envelope import Envelope
from organizador.entrada import Entrada


class TestDistribuicao(unittest.TestCase):
    def test_maiores_restos_conservam_a_sobra(self) -> None:
        envelopes = [
            Envelope("Reserva", 50),
            Envelope("Viagem", 30),
            Envelope("Lazer", 20),
            Envelope("Outros", 0),
        ]
        entradas = [Entrada("Extra", 107, date(2026, 12, 1))]
        resultado = calcular_mes(entradas, [], [], 2026, 12)

        valores = distribuir_sobra(resultado, envelopes)

        self.assertEqual(
            valores, {"Reserva": 54, "Viagem": 32, "Lazer": 21, "Outros": 0}
        )
        self.assertEqual(sum(valores.values()), resultado.sobra)
        self.assertTrue(all(type(valor) is int for valor in valores.values()))

    def test_desempate_independe_da_ordem_dos_envelopes(self) -> None:
        envelopes = [Envelope("Viagem", 50), Envelope("Lazer", 50)]
        resultado = ResultadoMensal(1, 0)
        esperado = {"Lazer": 1, "Viagem": 0}

        self.assertEqual(distribuir_sobra(resultado, envelopes), esperado)
        self.assertEqual(
            distribuir_sobra(resultado, envelopes[::-1]), esperado
        )

    def test_equilibrio_e_deficit_nao_geram_distribuicao(self) -> None:
        for gastos in (10, 11):
            with self.subTest(gastos=gastos):
                self.assertEqual(
                    distribuir_sobra(ResultadoMensal(10, gastos), []), {}
                )

    def test_distribuicao_exige_percentuais_validos_e_centavos_inteiros(
        self,
    ) -> None:
        with self.assertRaises(ValueError):
            distribuir_sobra(ResultadoMensal(100, 0), [Envelope("A", 99)])
        with self.assertRaises(TypeError):
            distribuir_sobra(ResultadoMensal(1.5, 0), [Envelope("A", 100)])
