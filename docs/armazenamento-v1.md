# Armazenamento local — KAN-30

O adaptador `ArmazenamentoSQLite` recebe o caminho de um arquivo local.
A interface futura deve fornecer uma pasta de dados fora do repositório.
Um banco novo retorna revisão zero e nenhum planejamento.

Cada gravação salva a conta completa em uma transação SQLite. O conteúdo
usa JSON com datas ISO, centavos inteiros e um formato identificado por
`PRAGMA user_version`. O método `carregar()` devolve o planejamento e sua
revisão. Passe essa revisão a `salvar()` e passe a usar o novo número que
o método retorna. Se outra sessão gravou primeiro, recarregue antes de
aplicar novas mudanças. O histórico de movimentos e as fotos mensais já
gravadas são protegidos contra substituição.

A restauração reconstrói os objetos de domínio e valida a sequência de
fechamentos. As fotos registradas mantêm nomes e percentuais históricos.
Os movimentos continuam sendo a origem do saldo. O formato guarda a foto
dos totais e dos envelopes, conforme o modelo da V1. A lista detalhada
histórica de entradas e compromissos segue a decisão pendente da modelagem.

## Cópia e recuperação

- Chame `criar_copia(destino)` para obter uma cópia consistente do SQLite,
  inclusive se o banco estiver aberto. Escolha um novo arquivo em uma pasta
  local que você controla. A cópia é verificada antes de ser publicada e um
  destino existente é preservado.
- Para recuperar, feche outras sessões e abra o arquivo de cópia como uma
  conta separada com `ArmazenamentoSQLite(caminho_da_copia)`. Confirme os
  dados e o último fechamento antes de passar a usar esse arquivo. Assim o
  banco anterior fica disponível para inspeção.
- Se o formato for mais novo ou desconhecido, use uma versão compatível da
  aplicação. A V1 tem somente a versão 1 do esquema, e uma migração deverá
  ser acrescentada quando houver alteração de formato.

A geração periódica e a seleção da cópia pela interface ficam para depois.
Como a cópia contém os mesmos dados financeiros da conta, mantenha-a em
uma pasta com acesso restrito.
