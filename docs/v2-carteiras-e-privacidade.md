# Carteiras e privacidade na V2 — KAN-33

Este é um desenho para revisão com base em RF23, RF28–RF30, RF41–RF42,
RN12, RN21 e RNF08. A versão local continua usando uma conta sem login.
Na V2, a identidade autenticada e a carteira são entidades distintas.

## Identidade, convite e acesso

- O serviço de autenticação identifica o usuário. O backend usa essa
  identidade para autorizar a operação sobre a carteira e seus recursos.
  Identificadores enviados pelo cliente só selecionam o recurso.
- A carteira individual tem exatamente um proprietário. Participar de uma
  carteira compartilhada não concede acesso a dados de carteiras privadas.
- A carteira compartilhada admite inicialmente até dois participantes ativos.
  Um participante ativo pode convidar alguém enquanto houver vaga. Um convite
  vincula carteira, e-mail, validade e status. O e-mail confirmado da sessão
  deve corresponder ao convite. O aceite é de uso único e cria a participação
  em transação que verifica a vaga. Convite pendente, vencido, recusado ou
  revogado não concede acesso.
- Operações de desligamento precisam revogar acesso futuro; o histórico
  financeiro da carteira continua preservado para os membros autorizados.
  Regras de saída, remoção pelo outro membro e retenção de dados após saída
  precisam de decisão de produto antes de implementação.

| Recurso | Proprietário da carteira individual | Participante ativo da compartilhada | Convite pendente ou pessoa externa |
|---|---|---|---|
| Dados da carteira individual | Acesso à própria | Acesso à própria, se também proprietário | Sem acesso |
| Dados da carteira compartilhada | Acesso mediante participação | Leitura e operações daquela carteira | Sem acesso |
| Convite | Acesso conforme papel na carteira de destino | Cria e consulta convites da carteira | Destinatário consulta e responde ao próprio convite |
| Renda de referência individual | Informa e consulta a sua | Consulta a própria renda e a proposta autorizada | Sem acesso |

## Isolamento e revisão

Aplicar a autorização a cada leitura e escrita, inclusive listagem, exportação,
notificações, históricos e recursos carregados por identificador. O cálculo
proporcional processa rendas em contexto privado, sem divulgar valores
absolutos nos resultados, eventos ou logs voltados a outros membros. Avisar
antes da ativação que propostas e proporções podem permitir inferência.
Revalidar participação no aceite, em transferências e ao revogar acesso.

Critérios para a futura implementação:

1. Aceitar um convite válido com a identidade correspondente habilita apenas a
   carteira compartilhada. Um aceite repetido não cria outra participação.
2. Sessões sem participação ativa falham ao ler, listar, editar ou exportar
   qualquer recurso da carteira, inclusive por URL ou identificador direto.
3. Um participante nunca recebe a renda absoluta ou dados da carteira privada
   do outro em resposta, histórico, exportação ou notificação.
4. Um participante desligado perde acesso imediatamente, preservando a
   integridade do histórico dos membros que permanecem.

A V1 não entra automaticamente nesse modelo. A migração precisa de escolha
explícita de titularidade e confirmação de quais dados serão compartilhados.
