# Notificações e metas na V2 — KAN-35

Especificação para revisão. Metas se baseiam em RF26 e RF35. Alertas de
vencimento permanecem uma evolução futura registrada na visão. Ambos entram
no planejamento da V2 e dependem de concluir a V1.

## Alertas de vencimento

O usuário escolhe ativar alertas, antecedência e horário silencioso.
Um alerta aponta para um compromisso ou parcela ativa em sua carteira.
A identificação de vencimentos em meses curtos precisa de decisão antes de
implementar a agenda. Usar fuso horário do usuário, cancelar ocorrências
futuras de compromissos encerrados e evitar duplicação após novo
processamento ou reinício. Para carteiras compartilhadas, revalidar a
participação antes de enviar. Por padrão, mostrar mensagem discreta sem
valores ou nomes em canais visíveis sem autenticação.

Critérios futuros:

- Ao ativar alertas, um vencimento elegível gera uma notificação por
  destinatário, ocorrência e antecedência configurada.
- Horários silenciosos e desativação impedem envio fora da preferência.
- Alterar um compromisso ou encerrar uma parcela cancela avisos obsoletos.
- Uma pessoa desligada deixa de receber alertas da carteira compartilhada.

## Metas individuais e compartilhadas

Uma meta pertence a uma carteira e pode estar vinculada a um envelope da
mesma carteira. Tem nome, valor-alvo em centavos, moeda e prazo mensal.
O realizado é calculado a partir dos valores efetivamente vinculados à meta.
Para meta aberta com meses disponíveis, a recomendação mensal em centavos é
o valor faltante dividido pelos meses úteis restantes, arredondado para
cima. Contar o mês do prazo e o mês corrente quando ainda estiver aberto.
Após o prazo, mostrar a meta como vencida caso ainda haja valor faltante.

Critérios futuros:

- Uma meta de 50.000 centavos com 20.000 realizados e três meses úteis
  restantes recomenda 10.000 centavos por mês. Com 29.999 realizados,
  recomenda 6.667 centavos por mês para cobrir o valor que falta.
- Propostas de contribuição ficam visíveis no planejamento e só compõem
  o realizado após registro confirmado.
- A meta atingida indica zero faltante. A meta vencida indica o saldo
  faltante e permite revisar o prazo. Alterações futuras preservam os
  registros dos períodos encerrados.
- Uma meta individual só é visível ao proprietário. Uma meta compartilhada
  usa as permissões e a moeda da carteira compartilhada.

Canais de entrega, consentimento e tratamento de vencimentos que caem em
dias inexistentes ficam para definição antes do desenvolvimento.
