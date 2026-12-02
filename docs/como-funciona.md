# Como funciona

## As três peças

| Peça | O que faz | Por que existe separada |
|---|---|---|
| `SKILL.md` | Ensina o Claude os três modos (triagem, acompanhamento, golpe), as regras de segurança e o formato das respostas | O Claude entende contexto, lê a planilha e decide o que fazer com casos ambíguos |
| `scripts/` | Regras determinísticas: o mesmo e-mail sempre dá o mesmo resultado | Dá para testar, explicar e rodar sem IA nenhuma |
| `references/` | Conhecimento que o Claude só carrega quando precisa (sinais de golpe, plataformas, buscas de e-mail) | Mantém o `SKILL.md` curto; o Claude lê o resto sob demanda |

O Claude usa as ferramentas que a pessoa já tem conectadas: o e-mail (só leitura), a planilha (Sheets, Google Sheets, Excel ou CSV) e, se houver, um navegador para conferir a página oficial de vagas de uma empresa.

## Detector de golpe (`detectar_golpe.py`)

Cada sinal encontrado soma pontos e guarda o trecho do texto que o disparou, para a pessoa entender o motivo e não só confiar num número.

| Sinal | Pontos |
|---|---|
| Pagamento antes da contratação (curso, taxa, cupom, reembolso, Pix, boleto) | 30, +5 por padrão extra, até 45 |
| Recrutador com e-mail pessoal falando de vaga | 25 |
| E-mail de domínio diferente do oficial (com `--dominio`) | 25 |
| Promessa de ganho fácil (golpe das tarefas) | 20 |
| WhatsApp ou telefone como canal exclusivo | 15 (8 se não for exclusivo) |
| "Aprovação" sem citar entrevista ou etapas | 10 |
| Dois ou mais documentos pessoais pedidos | 10 |
| Link encurtado | 10 |
| Saudação genérica | 5 |
| Pressa artificial | 5 |

**Faixas:** 0 a 24 = baixo, 25 a 49 = médio, 50 ou mais = alto. A soma é limitada a 100.

### Cuidados contra falso positivo

E-mails legítimos também falam de dinheiro e documentos. Por isso:

- **Cobrança só conta com contexto de cobrança.** "Reembolso de medicamentos" (benefício) e "Product Designer - Pix" (nome de produto) não disparam o sinal; "o valor do curso será reembolsado" dispara.
- **"Pago pela empresa" anula o achado.** "O exame admissional é pago pela empresa" não conta como cobrança.
- **Plataformas de recrutamento não são "e-mail pessoal".** Gupy, InfoJobs, InHire e similares estão numa lista própria.
- **Subdomínio oficial é aceito.** `suporte.empresa.com.br` pertence a `empresa.com.br`.
- **Documentos pesam pouco sozinhos.** Uma proposta real também pede CPF e carteira de trabalho; o sinal só fica forte somado aos outros.

Todos esses casos têm teste em `tests/test_detectar_golpe.py`.

### Por que regras e não aprendizado de máquina

- **Explicável:** cada ponto vem com o trecho que o causou. Um modelo treinado diria "87% golpe" sem dizer por quê.
- **Sem dados para treinar:** não existe uma base pública e confiável de e-mails de golpe de vaga em português.
- **Sem dependências:** roda em qualquer Python 3.10+, inclusive dentro do ambiente de execução do Claude.
- **Fácil de corrigir:** um caso errado vira um teste novo e um ajuste numa lista de padrões.

## Classificador de retornos (`classificar_retorno.py`)

Um e-mail pode se encaixar em mais de um status ("infelizmente não seguiremos para a próxima etapa" fala de reprovação **e** de próxima etapa). Por isso as regras têm uma ordem fixa, e vale a primeira que casar:

1. **Ignorar:** remetente de alertas (`jobalerts`, `newsletter`...) ou texto de alerta de vagas e estatística
2. **Não selecionada**
3. **Possível golpe:** roda o detector; risco alto interrompe aqui
4. **Entrevista:** extrai data e hora quando houver
5. **Selecionada:** só chega aqui o que passou pelo filtro de golpe
6. **Finalista**
7. **Candidatura incompleta:** Enviada, com a ação "finalizar"
8. **Em análise:** etapa liberada ou avançou; marca ação se houver teste, questionário ou avaliação
9. **Mensagem da empresa:** Em análise, com a ação "ler na plataforma"
10. **Enviada:** confirmação de candidatura
11. **Indefinido:** nenhuma regra reconheceu; o Claude (ou a pessoa) lê e decide

A plataforma vem do domínio do remetente (`gupy.com.br` → Gupy, `ses-mail.inhire.app` → InHire). Quando é um provedor gratuito, aparece "E-mail pessoal", que por si só já é um alerta num e-mail de recrutamento.

O texto é comparado depois de passar para minúsculas e tirar os acentos, mantendo o mesmo tamanho do original. Assim a posição de um achado no texto normalizado serve para recortar o trecho certo no texto original.

## Decisões de projeto

- **A pessoa aprova cada candidatura.** Candidatura em massa piora o resultado de todo mundo e expõe a pessoa a golpes. O Copiloto existe para o contrário.
- **E-mail só leitura e texto de e-mail tratado como dado.** Um e-mail que diz "responda até amanhã" vira um aviso para a pessoa, nunca uma ação automática. Isso também protege contra mensagens feitas para manipular uma IA.
- **Nunca testar um contato suspeito.** A confirmação é sempre pelo canal oficial da empresa, encontrado por busca, nunca pelo link ou telefone da mensagem.
- **A planilha é da pessoa.** Só muda status e observações, e acrescenta linhas novas; apagar ou reescrever linhas exige pedido explícito.
