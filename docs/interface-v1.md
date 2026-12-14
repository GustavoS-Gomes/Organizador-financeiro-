# Interface desktop da V1 — KAN-31 e KAN-32

Execute na raiz do projeto com Python 3.14 e Tcl/Tk disponível.

```sh
python3.14 -B -m organizador.interface
```

Por padrão, a aplicação usa
`~/.organizador-financeiro/planejamento.sqlite3`. Para experimentar
sem misturar dados com a conta habitual, indique outro arquivo local.

```sh
python3.14 -B -m organizador.interface --banco /tmp/organizador-teste.sqlite3
```

1. Selecione **Configurar envelopes**. Informe o mês inicial, os nomes,
   os percentuais que somam 100% e o saldo inicial de cada envelope.
2. Cadastre entradas, compromissos e parcelamentos. Use os botões de
   navegação ou **Ir para mês** para consultar o resumo calculado.
3. No primeiro mês aberto, selecione **Fechar mês**. Informe os gastos
   por envelope e o total real que corresponde a esses envelopes. Se
   houver estouro, indique o envelope de origem da cobertura. Inclua
   transferências remanescentes que queira confirmar, se aplicável.
4. Confira o esperado, o real e a diferença. Confirme para gravar a foto
   e os movimentos na mesma revisão SQLite ou volte ao formulário.
5. Selecione um mês na aba **Histórico** para consultar a foto gravada.

Os formulários aceitam euros com vírgula ou ponto decimal. O aplicativo
processa valores em centavos inteiros. A aba Envelopes mostra o saldo
disponível antes do fechamento de um mês aberto ou o saldo final
registrado para um mês fechado. Meses futuros usam os saldos disponíveis
hoje, sem projetar movimentos ainda não confirmados.

A foto histórica contém os totais, a conciliação e os dados dos
envelopes. O histórico detalhado de lançamentos não faz parte dessa foto.
Os envelopes são cadastrados na configuração inicial. Depois disso, a
tela permite ajustar os percentuais e os destinos da política de sobra.
A proposta automática de transferências conforme a política MOVER
continua como pendência do RF18 na KAN-7. O formulário recebe
transferências escolhidas pelo usuário.
