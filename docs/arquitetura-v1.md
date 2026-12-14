# Arquitetura local da V1 — KAN-29

## Decisão

Usar uma interface desktop com **Tkinter/ttk** e persistência local com
**SQLite**, por meio de `sqlite3`. O domínio Python continua independente
da interface e do armazenamento. A lógica de cálculo, distribuição,
fechamento e conciliação permanece no domínio. A interface chama os casos
de uso, traduz as validações para mensagens em português e formata
centavos em euros conforme RNF07.

## Opções de interface

| Opção | Vantagens | Limitações e impacto no MVP |
|---|---|---|
| Terminal | Baixo custo, fácil automatização, execução sem ambiente gráfico | Navegação por mês e preenchimento de vários envelopes exigem mais comandos. É apropriado para diagnóstico, menos adequado ao uso cotidiano previsto. |
| Tkinter/ttk | Formulários, navegação e tabelas no desktop. Usa a biblioteca padrão na instalação de Python verificada. | Requer Tcl/Tk no computador. Distribuição como executável e suporte móvel ficam fora desta entrega. |
| Interface web local | Usa o navegador e facilita evoluir a apresentação visual | Exige gerenciar servidor local, porta, templates e o ciclo de execução de uma segunda camada. Aumenta a curva de aprendizado do MVP. |

## Opções de armazenamento

| Opção | Vantagens | Limitações e impacto no MVP |
|---|---|---|
| JSON em arquivo | Legível e simples de começar | Uma atualização que combina movimentos e fechamento exige gravação temporária, sincronização e substituição atômica próprias. Concorrência e validação cruzada recaem sobre a aplicação. |
| SQLite | Arquivo local, transações, restrições de integridade e consultas. Funciona com `sqlite3` da biblioteca padrão. | Exige esquema versionado, conversão explícita dos objetos de domínio e testes de migração quando o esquema mudar. |

## Contratos para a implementação

- **KAN-30 e RNF03–RNF05.** Guardar centavos inteiros e datas ISO. Versionar
  o formato, preservar as chaves dos envelopes e persistir o fechamento,
  a conciliação e seus movimentos na mesma transação. Restaurar a foto
  histórica como gravada. O saldo dos envelopes continua derivado dos
  movimentos. Testar reinicialização, reversão de gravação e proteção contra
  sobrescrita concorrente.
- **KAN-31 e RF07, RF08, RF21.** Permitir navegar entre meses. Meses abertos
  mostram o cálculo do domínio. Meses fechados mostram a foto gravada,
  incluindo dados históricos dos envelopes.
- **KAN-32 e RF01, RF03, RF06, RF09–RF10, RF15–RF20.** Separar leitura dos
  formulários, prévia e confirmação. Manter as regras financeiras nos casos
  de uso. A proposta automática da política MOVER é trabalho do RF18 no
  fluxo KAN-7 e precisa ser distinguida das transferências confirmadas.

O arquivo da conta deve ficar no dispositivo e fora do versionamento. A V1
continua com uma única conta e sem login. O suporte ao usuário concentra-se
no computador, com dados de demonstração fictícios.

## Verificação do ambiente

A importação de `sqlite3` e `tkinter` em Python 3.14 funcionou neste
workspace. O ambiente reportou SQLite 3.50.4 e Tk 8.6. A abertura de uma
janela deve ser verificada quando a interface estiver disponível.
