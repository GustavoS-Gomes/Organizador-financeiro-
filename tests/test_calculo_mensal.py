import unittest
from datetime import date

from organizador.calculo_mensal import (
    calcular_mes,
    gerar_resumo_mensal,
    total_compromissos_mes,
)
from organizador.compromisso import Compromisso
from organizador.entrada import Entrada
from organizador.parcelamento import Parcelamento


class DadosMensais(unittest.TestCase):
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


class TestCalculoMensal(DadosMensais):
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


class TestResumoMensal(DadosMensais):
    def test_lancamentos_e_totais(self) -> None:
        resumo = gerar_resumo_mensal(
            self.entradas, self.compromissos, self.parcelamentos, 2026, 12
        )

        self.assertEqual((resumo.ano, resumo.mes), (2026, 12))
        self.assertEqual(resumo.entradas, tuple(self.entradas))
        self.assertEqual(
            resumo.compromissos_recorrentes, tuple(self.compromissos)
        )
        self.assertEqual(
            [
                (parcela.parcelamento, parcela.numero_parcela)
                for parcela in resumo.parcelas_devidas
            ],
            [(self.parcelamentos[0], 2), (self.parcelamentos[1], 3)],
        )
        self.assertEqual(resumo.total_compromissos_recorrentes, 64000)
        self.assertEqual(resumo.total_parcelamentos, 20000)
        self.assertEqual(resumo.resultado.total_entradas, 150000)
        self.assertEqual(resumo.resultado.total_compromissos, 84000)
        self.assertEqual(resumo.resultado.sobra, 66000)
        self.assertFalse(resumo.resultado.deficit)
        self.assertEqual(resumo.resultado.disponivel_distribuicao, 66000)

    def test_filtro_na_virada_de_ano(self) -> None:
        janeiro = Entrada("Extra", 25000, date(2027, 1, 5))
        recorrencia_encerrada = Compromisso(
            "Seguro", 3000, 10, 2026, 1, 2026, 12
        )
        parcelamento_encerrado = Parcelamento("Mesa", 2000, 1, 2026, 12)
        resumo = gerar_resumo_mensal(
            [*self.entradas, janeiro],
            [self.compromissos[0], recorrencia_encerrada],
            [self.parcelamentos[0], parcelamento_encerrado],
            2027,
            1,
        )

        self.assertEqual(resumo.entradas, (janeiro,))
        self.assertEqual(
            resumo.compromissos_recorrentes, (self.compromissos[0],)
        )
        self.assertEqual(len(resumo.parcelas_devidas), 1)
        parcela = resumo.parcelas_devidas[0]
        self.assertIs(parcela.parcelamento, self.parcelamentos[0])
        self.assertEqual(parcela.numero_parcela, 3)
        self.assertEqual(resumo.total_compromissos_recorrentes, 60000)
        self.assertEqual(resumo.total_parcelamentos, 15000)
        self.assertEqual(resumo.resultado.total_entradas, 25000)
        self.assertEqual(resumo.resultado.total_compromissos, 75000)

    def test_resumo_vazio(self) -> None:
        resumo = gerar_resumo_mensal(
            self.entradas, self.compromissos, self.parcelamentos, 2028, 1
        )

        self.assertEqual(resumo.entradas, ())
        self.assertEqual(resumo.compromissos_recorrentes, ())
        self.assertEqual(resumo.parcelas_devidas, ())
        self.assertEqual(resumo.total_compromissos_recorrentes, 0)
        self.assertEqual(resumo.total_parcelamentos, 0)
        self.assertEqual(resumo.resultado.total_entradas, 0)
        self.assertEqual(resumo.resultado.total_compromissos, 0)
        self.assertEqual(resumo.resultado.sobra, 0)
        self.assertFalse(resumo.resultado.deficit)
        self.assertEqual(resumo.resultado.disponivel_distribuicao, 0)

    def test_resultado_do_resumo_em_equilibrio_e_deficit(self) -> None:
        for renda, sobra, deficit in (
            (84000, 0, False),
            (50000, -34000, True),
        ):
            with self.subTest(renda=renda):
                resumo = gerar_resumo_mensal(
                    [Entrada("Salário", renda, date(2026, 12, 5))],
                    self.compromissos,
                    self.parcelamentos,
                    2026,
                    12,
                )

                self.assertEqual(resumo.resultado.sobra, sobra)
                self.assertEqual(resumo.resultado.deficit, deficit)
                self.assertEqual(resumo.resultado.disponivel_distribuicao, 0)


if __name__ == "__main__":
    unittest.main()
