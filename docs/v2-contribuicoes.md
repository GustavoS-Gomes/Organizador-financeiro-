# Estratégias de contribuição na V2 — KAN-34

Especificação para revisão conforme RF31–RF43 e RN15–RN25. O plano pertence a
uma carteira compartilhada e a um mês. Ele inclui meta em centavos, moeda e
método. Um serviço seleciona a estratégia, calcula a proposta e compara o total
com a meta. Cada estratégia recebe os participantes elegíveis em ordem estável
por identificador e devolve valores inteiros. A proposta não movimenta saldos.

| Estratégia | Regra |
|---|---|
| Igualitária | Dividir a meta pelo número de participantes com `divmod`. Atribuir um centavo adicional aos primeiros identificadores até distribuir o resto. |
| Proporcional | Para cada pessoa, dividir `meta × renda_individual` pela soma das rendas com `divmod`. Distribuir os centavos pendentes por maior resto, com desempate por identificador. Se todos os pesos forem zero, solicitar outro método ou novas rendas. |
| Flexível | Validar os valores informados e comparar sua soma com a meta. Preservar os valores aprovados pelo usuário e mostrar a falta ou o excedente. |

Validar meta, rendas e valores como inteiros não negativos. Exigir pelo menos
um participante elegível e recusar operações financeiras entre moedas
distintas até existir regra explícita de conversão. Para o mesmo plano,
método e entradas, a simulação deve ser determinística.

## Exemplos verificáveis

| Entrada em centavos | Resultado esperado |
|---|---|
| Igualitária, meta 101 e pessoas A e B | A 51, B 50 |
| Proporcional, meta 140.000 e rendas 200.000 e 160.000 | A 77.778, B 62.222 |
| Proporcional, meta 1 e pesos iguais | A 1, B 0 pelo desempate por identificador |
| Proporcional, meta 101 e rendas 0 e 100 | A 0, B 101 |
| Proporcional com soma de rendas 0 | Proposta recusada |
| Flexível, meta 140.000 e propostas 50.000 e 60.000 | Falta planejada de 30.000 |
| Flexível, meta 140.000 e propostas 90.000 e 60.000 | Excedente planejado de 10.000 |

## Confirmação e privacidade

Exibir separadamente o planejado, o realizado e o restante a realizar,
calculado sobre as contribuições confirmadas. Confirmar registra uma
transferência virtual única com débito e crédito atômicos e chave de
idempotência. O evento não cria renda externa no consolidado. Alterações
na estratégia valem para propostas abertas e períodos futuros, preservando
o histórico realizado e meses fechados.

As rendas absolutas são insumos privados processados no serviço. Registrar
o aviso de inferência antes de ativar o método proporcional e restringir
respostas compartilhadas aos resultados autorizados. Os testes futuros
devem verificar conservação de centavos, resultados determinísticos,
ausência de débito na simulação e idempotência da confirmação.
