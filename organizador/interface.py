import argparse
import re
import sqlite3
import tkinter as tk
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

from organizador.aplicacao import Aplicacao
from organizador.armazenamento import ArmazenamentoSQLite, ConflitoDeRevisao
from organizador.compromisso import Compromisso
from organizador.entrada import Entrada
from organizador.envelope import Envelope, PoliticaSobra
from organizador.fechamento import Fechamento
from organizador.parcelamento import Parcelamento


MESES = (
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
)
ERROS = (ValueError, TypeError, sqlite3.Error, ConflitoDeRevisao, OSError)


def euros(valor: int) -> str:
    inteiro, centavos = divmod(abs(valor), 100)
    sinal = "-" if valor < 0 else ""
    return f"{sinal}{inteiro},{centavos:02d} €"


def ler_euros(texto: str) -> int:
    partes = re.fullmatch(r"([0-9]+)(?:[,.]([0-9]{1,2}))?", texto.strip())
    if partes is None:
        raise ValueError("Informe um valor em euros, por exemplo 12,50.")
    inteiro, centavos = partes.groups()
    return int(inteiro) * 100 + int((centavos or "").ljust(2, "0"))


def ler_mes(texto: str) -> date:
    try:
        return date.fromisoformat(f"{texto.strip()}-01")
    except ValueError as erro:
        raise ValueError("Informe o mês no formato AAAA-MM.") from erro


def ler_data(texto: str) -> date:
    try:
        return date.fromisoformat(texto.strip())
    except ValueError as erro:
        raise ValueError("Informe a data no formato AAAA-MM-DD.") from erro


class Formulario(simpledialog.Dialog):
    def __init__(
        self,
        pai: tk.Misc,
        titulo: str,
        campos: Sequence[tuple[str, str]],
        enviar: Callable[[list[str]], bool],
    ) -> None:
        self._campos = campos
        self._enviar = enviar
        self._entradas: list[ttk.Entry] = []
        super().__init__(pai, titulo)

    def body(self, master: tk.Frame) -> ttk.Entry:
        for linha, (rotulo, valor) in enumerate(self._campos):
            ttk.Label(master, text=rotulo).grid(
                row=linha, column=0, sticky="w", padx=8, pady=3
            )
            entrada = ttk.Entry(master, width=28)
            entrada.insert(0, valor)
            entrada.grid(row=linha, column=1, sticky="ew", padx=8, pady=3)
            self._entradas.append(entrada)
        return self._entradas[0]

    def buttonbox(self) -> None:
        botoes = ttk.Frame(self, padding=8)
        ttk.Button(botoes, text="Continuar", command=self.ok).pack(side="left")
        ttk.Button(botoes, text="Cancelar", command=self.cancel).pack(
            side="left", padx=8
        )
        self.bind("<Return>", self.ok)
        self.bind("<Escape>", self.cancel)
        botoes.pack()

    def validate(self) -> bool:
        try:
            return self._enviar([entrada.get() for entrada in self._entradas])
        except ERROS as erro:
            messagebox.showerror("Verifique os dados", str(erro), parent=self)
            return False


class JanelaMensal:
    def __init__(self, raiz: tk.Tk, app: Aplicacao) -> None:
        self.app = app
        self.raiz = raiz
        self.mes = app.fechamento.proximo_mes if app.iniciado else (
            date.today().replace(day=1)
        )
        raiz.title("Organizador Financeiro")
        raiz.minsize(800, 570)

        conteudo = ttk.Frame(raiz, padding=18)
        conteudo.pack(fill="both", expand=True)
        nav = ttk.Frame(conteudo)
        nav.pack(fill="x")
        ttk.Button(
            nav, text="‹ Anterior", command=lambda: self.navegar(-1)
        ).pack(side="left")
        self.periodo = ttk.Label(nav, font=("TkDefaultFont", 18, "bold"))
        self.periodo.pack(side="left", padx=16)
        ttk.Button(
            nav, text="Próximo ›", command=lambda: self.navegar(1)
        ).pack(side="left")
        ttk.Button(nav, text="Ir para mês", command=self.ir_para_mes).pack(
            side="right"
        )
        self.estado = ttk.Label(conteudo)
        self.estado.pack(anchor="w", pady=(10, 0))

        faixa = ttk.Frame(conteudo)
        faixa.pack(fill="x", pady=12)
        self.totais = []
        rotulos = ("Entradas", "Compromissos", "Sobra")
        for posicao, rotulo in enumerate(rotulos):
            grupo = ttk.LabelFrame(faixa, text=rotulo, padding=10)
            grupo.grid(row=0, column=posicao, sticky="ew", padx=4)
            faixa.columnconfigure(posicao, weight=1)
            valor = ttk.Label(grupo, font=("TkDefaultFont", 16, "bold"))
            valor.pack(anchor="w")
            self.totais.append(valor)

        abas = ttk.Notebook(conteudo)
        abas.pack(fill="both", expand=True)
        self.lancamentos = self._tabela(
            abas, "Lançamentos", ("Tipo", "Descrição", "Valor")
        )
        self.envelopes = self._tabela(
            abas, "Envelopes", ("Envelope", "Percentual", "Saldo", "Gasto")
        )
        self.historico = self._tabela(
            abas, "Histórico", ("Mês fechado", "Sobra", "Diferença")
        )
        self.historico.bind("<<TreeviewSelect>>", self.abrir_historico)

        acoes = ttk.Frame(conteudo)
        acoes.pack(fill="x", pady=(12, 0))
        self.configurar = ttk.Button(
            acoes, text="Configurar envelopes", command=self.configuracao
        )
        self.configurar.pack(side="left", padx=2)
        self.botoes = []
        for titulo, acao in (
            ("Nova entrada", self.nova_entrada),
            ("Novo compromisso", self.novo_compromisso),
            ("Novo parcelamento", self.nova_parcela),
            ("Fechar mês", self.fechar_mes),
        ):
            botao = ttk.Button(acoes, text=titulo, command=acao)
            botao.pack(side="left", padx=2)
            self.botoes.append(botao)
        self.atualizar()

    @staticmethod
    def _tabela(
        abas: ttk.Notebook, nome: str, colunas: tuple[str, ...]
    ) -> ttk.Treeview:
        quadro = ttk.Frame(abas, padding=8)
        abas.add(quadro, text=nome)
        arvore = ttk.Treeview(quadro, columns=colunas, show="headings")
        barra = ttk.Scrollbar(quadro, orient="vertical", command=arvore.yview)
        arvore.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        arvore.pack(fill="both", expand=True)
        for coluna in colunas:
            arvore.heading(coluna, text=coluna)
            arvore.column(coluna, minwidth=80, width=155)
        return arvore

    def navegar(self, passo: int) -> None:
        ano, mes = divmod(self.mes.year * 12 + self.mes.month - 1 + passo, 12)
        if 1 <= ano <= 9999:
            self.mes = date(ano, mes + 1, 1)
            self.atualizar()

    def ir_para_mes(self) -> None:
        def enviar(valores: list[str]) -> bool:
            self.mes = ler_mes(valores[0])
            self.atualizar()
            return True

        Formulario(self.raiz, "Ir para mês", [("Mês (AAAA-MM)", "")], enviar)

    def abrir_historico(self, _evento: tk.Event) -> None:
        selecao = self.historico.selection()
        if selecao:
            self.mes = date.fromisoformat(selecao[0])
            self.atualizar()

    def atualizar(self) -> None:
        nome_mes = MESES[self.mes.month - 1]
        self.periodo.configure(text=f"{nome_mes} {self.mes.year}")
        for tabela in (self.lancamentos, self.envelopes, self.historico):
            tabela.delete(*tabela.get_children())
        for botao in self.botoes:
            botao.state(["!disabled"] if self.app.iniciado else ["disabled"])
        if not self.app.iniciado:
            self.estado.configure(text="Configure os envelopes para começar.")
            for rotulo in self.totais:
                rotulo.configure(text="—")
            return

        resumo = self.app.resumo(self.mes)
        servico = self.app.fechamento
        for foto in servico.listar_fechamentos():
            self.historico.insert(
                "", "end", iid=date(foto.ano, foto.mes, 1).isoformat(),
                values=(f"{foto.mes:02d}/{foto.ano}", euros(foto.sobra),
                        euros(foto.conciliacao.diferenca)),
            )

        if isinstance(resumo, Fechamento):
            resultado = resumo
            conciliacao = resumo.conciliacao
            self.estado.configure(
                text=f"Fechado · Esperado {euros(conciliacao.total_esperado)}"
                f" · Real {euros(conciliacao.total_real)}"
                f" · Diferença {euros(conciliacao.diferenca)}"
            )
            for item in resumo.envelopes:
                self.envelopes.insert(
                    "", "end", values=(
                        item.nome, f"{item.percentual}%",
                        euros(item.saldo_final), euros(item.gasto),
                    )
                )
        else:
            resultado = resumo.resultado
            self.estado.configure(text="Mês aberto")
            for item in resumo.entradas:
                self._lancamento(
                    "Entrada", item.descricao, item.valor_centavos
                )
            for item in resumo.compromissos_recorrentes:
                self._lancamento(
                    "Compromisso", item.descricao, item.valor_centavos
                )
            for item in resumo.parcelas_devidas:
                parcela = item.parcelamento
                self._lancamento(
                    "Parcela", f"{parcela.descricao} · {item.numero_parcela}"
                    f"/{parcela.numero_parcelas}",
                    parcela.valor_parcela_centavos,
                )
            saldos = self.app.saldos(self.mes)
            for item in servico.envelopes:
                self.envelopes.insert(
                    "", "end", values=(item.nome, f"{item.percentual}%",
                                       euros(saldos[item.nome]), "—")
                )
        self.botoes[-1].state(
            ["!disabled"] if self.mes == servico.proximo_mes else ["disabled"]
        )
        valores = (
            resultado.total_entradas, resultado.total_compromissos,
            resultado.sobra,
        )
        for rotulo, valor in zip(self.totais, valores, strict=True):
            rotulo.configure(text=euros(valor))

    def _lancamento(self, tipo: str, descricao: str, valor: int) -> None:
        self.lancamentos.insert(
            "", "end", values=(tipo, descricao, euros(valor))
        )

    def nova_entrada(self) -> None:
        def criar(valores: list[str]) -> Entrada:
            nome, valor, data = valores
            return Entrada(nome, ler_euros(valor), ler_data(data))

        self._cadastro("Nova entrada", [
            ("Descrição", ""), ("Valor (€)", ""),
            ("Data (AAAA-MM-DD)", self.mes.isoformat()),
        ], criar)

    def novo_compromisso(self) -> None:
        def criar(valores: list[str]) -> Compromisso:
            nome, valor, dia, inicio, fim = valores
            primeiro, ultimo = ler_mes(inicio), ler_mes(fim)
            return Compromisso(
                nome, ler_euros(valor), int(dia), primeiro.year,
                primeiro.month, ultimo.year, ultimo.month,
            )

        self._cadastro("Novo compromisso", [
            ("Descrição", ""), ("Valor mensal (€)", ""),
            ("Dia de vencimento", "1"),
            ("Início (AAAA-MM)", self.mes.isoformat()[:7]),
            ("Fim (AAAA-MM)", ""),
        ], criar)

    def nova_parcela(self) -> None:
        def criar(valores: list[str]) -> Parcelamento:
            nome, valor, quantidade, inicio = valores
            mes = ler_mes(inicio)
            return Parcelamento(
                nome, ler_euros(valor), int(quantidade), mes.year, mes.month
            )

        self._cadastro("Novo parcelamento", [
            ("Descrição", ""), ("Valor da parcela (€)", ""),
            ("Quantidade de parcelas", "1"),
            ("Primeira parcela (AAAA-MM)", self.mes.isoformat()[:7]),
        ], criar)

    def _cadastro(
        self, titulo: str, campos: Sequence[tuple[str, str]],
        criar: Callable[[list[str]], Entrada | Compromisso | Parcelamento],
    ) -> None:
        def enviar(valores: list[str]) -> bool:
            self.app.cadastrar(criar(valores))
            self.atualizar()
            return True

        Formulario(self.raiz, titulo, campos, enviar)

    def configuracao(self) -> None:
        if self.app.iniciado:
            self._configuracao_existente()
            return
        quantidade = simpledialog.askinteger(
            "Configuração inicial", "Quantos envelopes deseja configurar?",
            parent=self.raiz, minvalue=1,
        )
        if quantidade is None:
            return
        campos = [("Mês inicial (AAAA-MM)", self.mes.isoformat()[:7])]
        for numero in range(1, quantidade + 1):
            campos.extend([
                (f"Envelope {numero}", ""),
                (f"Percentual {numero}", "100" if quantidade == 1 else ""),
                (f"Saldo inicial {numero} (€)", "0"),
                (f"Mover sobra de {numero} para (opcional)", ""),
            ])

        def enviar(valores: list[str]) -> bool:
            mes = ler_mes(valores[0])
            envelopes, saldos = [], {}
            for nome, percentual, saldo, destino in zip(
                valores[1::4], valores[2::4], valores[3::4], valores[4::4],
                strict=True,
            ):
                envelope = self._envelope(nome, percentual, destino)
                envelopes.append(envelope)
                saldos[envelope.nome] = ler_euros(saldo)
            self.app.iniciar(mes, envelopes, saldos)
            self.mes = mes
            self.atualizar()
            return True

        Formulario(self.raiz, "Configuração inicial", campos, enviar)

    def _configuracao_existente(self) -> None:
        envelopes = self.app.fechamento.envelopes
        campos = []
        for item in envelopes:
            campos.extend([
                (f"{item.nome} (%)", str(item.percentual)),
                (f"Destino de {item.nome}", item.destino_sobra or ""),
            ])

        def enviar(valores: list[str]) -> bool:
            self.app.configurar_envelopes([
                self._envelope(envelope.nome, percentual, destino)
                for envelope, percentual, destino in zip(
                    envelopes, valores[::2], valores[1::2], strict=True
                )
            ])
            self.atualizar()
            return True

        Formulario(self.raiz, "Percentuais e destino da sobra", campos, enviar)

    @staticmethod
    def _envelope(nome: str, percentual: str, destino: str) -> Envelope:
        destino = destino.strip()
        politica = PoliticaSobra.MOVER if destino else PoliticaSobra.MANTER
        return Envelope(nome, int(percentual), politica, destino or None)

    def fechar_mes(self) -> None:
        envelopes = self.app.fechamento.envelopes
        campos = [("Total real guardado (€)", "")]
        for item in envelopes:
            campos.extend([
                (f"Gasto de {item.nome} (€)", "0"),
                (f"Cobrir {item.nome} com (se necessário)", ""),
                (f"Transferir de {item.nome} para (opcional)", ""),
                (f"Valor da transferência de {item.nome} (€)", "0"),
            ])

        def enviar(valores: list[str]) -> bool:
            total_real = ler_euros(valores[0])
            gastos, coberturas, transferencias = {}, {}, []
            for envelope, gasto, origem, destino, valor in zip(
                envelopes, valores[1::4], valores[2::4],
                valores[3::4], valores[4::4], strict=True,
            ):
                nome = envelope.nome
                gastos[nome] = ler_euros(gasto)
                if origem.strip():
                    coberturas[nome] = origem.strip()
                inteiro = ler_euros(valor)
                if destino.strip() or inteiro:
                    if not destino.strip() or inteiro == 0:
                        raise ValueError(
                            "Informe destino e valor da transferência."
                        )
                    transferencias.append((nome, destino.strip(), inteiro))
            argumentos = (
                self.mes, gastos, total_real, coberturas, transferencias
            )
            previa = self.app.apurar_fechamento(*argumentos)
            conciliacao = previa.conciliacao
            if not messagebox.askyesno(
                "Confirmar fechamento",
                f"Esperado: {euros(conciliacao.total_esperado)}\n"
                f"Real: {euros(conciliacao.total_real)}\n"
                f"Diferença: {euros(conciliacao.diferenca)}\n\n"
                "Confirma o fechamento definitivo deste mês?",
                parent=self.raiz,
            ):
                return False
            self.app.apurar_fechamento(*argumentos, confirmar=True)
            self.atualizar()
            return True

        Formulario(self.raiz, "Fechamento mensal", campos, enviar)


def main() -> None:
    parser = argparse.ArgumentParser(description="Organizador Financeiro")
    parser.add_argument("--banco", type=Path, help="Arquivo SQLite local")
    args = parser.parse_args()
    caminho = args.banco or (
        Path.home() / ".organizador-financeiro" / "planejamento.sqlite3"
    )
    raiz = tk.Tk()
    try:
        caminho = caminho.expanduser()
        caminho.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        app = Aplicacao(ArmazenamentoSQLite(caminho))
        JanelaMensal(raiz, app)
    except ERROS as erro:
        messagebox.showerror("Falha ao abrir", str(erro), parent=raiz)
        raiz.destroy()
        return
    raiz.mainloop()


if __name__ == "__main__":
    main()
