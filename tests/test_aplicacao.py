import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from organizador.aplicacao import Aplicacao
from organizador.armazenamento import ArmazenamentoSQLite, ConflitoDeRevisao
from organizador.calculo_mensal import ResumoMensal
from organizador.compromisso import Compromisso
from organizador.entrada import Entrada
from organizador.envelope import Envelope
from organizador.fechamento import Fechamento
from organizador.interface import euros, ler_euros, ler_mes
from organizador.parcelamento import Parcelamento


class TestAplicacao(unittest.TestCase):
    def setUp(self) -> None:
        pasta = self.enterContext(TemporaryDirectory())
        self.banco = ArmazenamentoSQLite(Path(pasta) / "teste.sqlite3")
        self.app = Aplicacao(self.banco)
        self.mes = date(2026, 12, 1)
        self.app.iniciar(
            self.mes, [Envelope("Reserva", 60), Envelope("Lazer", 40)],
            {"Reserva": 500, "Lazer": 200},
        )

    def test_cadastros_compõem_resumo_e_reabrem(self) -> None:
        self.app.cadastrar(Entrada("Renda", 1000, self.mes))
        self.app.cadastrar(Compromisso("Conta", 90, 1, 2026, 12, 2027, 1))
        self.app.cadastrar(Parcelamento("Compra", 10, 2, 2026, 12))

        reaberto = Aplicacao(self.banco)
        resumo = reaberto.resumo(self.mes)
        assert isinstance(resumo, ResumoMensal)
        self.assertEqual(resumo.resultado.total_entradas, 1000)
        self.assertEqual(resumo.resultado.total_compromissos, 100)
        self.assertEqual(resumo.resultado.sobra, 900)
        self.assertEqual(resumo.parcelas_devidas[0].numero_parcela, 1)
        self.assertEqual(
            reaberto.saldos(self.mes), {"Reserva": 500, "Lazer": 200}
        )

    def test_prever_validar_e_confirmar_pela_mesma_api(self) -> None:
        self.app.cadastrar(Entrada("Renda", 1000, self.mes))
        gastos = {"Lazer": 300}
        with self.assertRaisesRegex(ValueError, "cobertura"):
            self.app.apurar_fechamento(self.mes, gastos, 1400, {}, ())

        argumentos = (self.mes, gastos, 1399, {"Lazer": "Reserva"}, ())
        previa = self.app.apurar_fechamento(*argumentos)
        self.assertEqual(previa.conciliacao.diferenca, -1)
        persistido = Aplicacao(self.banco)
        self.assertIsInstance(persistido.resumo(self.mes), ResumoMensal)
        foto = self.app.apurar_fechamento(*argumentos, confirmar=True)
        self.assertEqual(foto, previa)
        reaberto = Aplicacao(self.banco)
        self.assertEqual(reaberto.resumo(self.mes), foto)
        self.assertIsInstance(reaberto.resumo(self.mes), Fechamento)
        self.assertEqual(
            reaberto.saldos(date(2027, 1, 1)),
            {item.nome: item.saldo_final for item in foto.envelopes},
        )
        with self.assertRaisesRegex(ValueError, "mês aberto"):
            reaberto.cadastrar(Entrada("Retroativa", 100, self.mes))

    def test_falha_ao_salvar_nao_fecha_mes_em_memoria(self) -> None:
        outra = Aplicacao(self.banco)
        self.app.cadastrar(Entrada("Renda", 1000, self.mes))
        with self.assertRaises(ConflitoDeRevisao):
            outra.apurar_fechamento(self.mes, {}, 700, {}, (), confirmar=True)
        self.assertIsInstance(outra.resumo(self.mes), ResumoMensal)

    def test_percentuais_invalidos_nao_substituem_configuracao(self) -> None:
        antes = self.app.fechamento.envelopes
        with self.assertRaisesRegex(ValueError, "100%"):
            self.app.configurar_envelopes(
                [Envelope("Reserva", 60), Envelope("Lazer", 39)]
            )
        self.assertEqual(Aplicacao(self.banco).fechamento.envelopes, antes)


class TestFormatosDaInterface(unittest.TestCase):
    def test_valores_em_euros_sem_float(self) -> None:
        self.assertEqual(ler_euros(" 12,05 "), 1205)
        self.assertEqual(ler_euros("0.1"), 10)
        self.assertEqual(euros(-1205), "-12,05 €")
        with self.assertRaises(ValueError):
            ler_euros("0,001")

    def test_mes_em_formato_visivel(self) -> None:
        self.assertEqual(ler_mes("2026-12"), date(2026, 12, 1))
        with self.assertRaisesRegex(ValueError, "AAAA-MM"):
            ler_mes("2026-13")
