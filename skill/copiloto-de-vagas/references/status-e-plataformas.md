# Status da planilha e e-mails de cada plataforma

## Status da planilha

| Status | Quando usar |
|---|---|
| Enviada | Candidatura feita e confirmada, sem retorno ainda. Também vale para candidatura começada e não finalizada, com a ação "finalizar" na observação. |
| Em análise | Avançou de etapa, recebeu teste ou questionário, ou a empresa mandou mensagem. |
| Entrevista | Convite ou entrevista marcada, inclusive entrevista por IA. |
| Finalista | Etapa final, depois das entrevistas. |
| Selecionada | Proposta ou aprovação **que passou na checagem de golpe**. |
| Não selecionada | Reprovação, eliminação por pergunta obrigatória, processo encerrado. |
| Desisti | A própria pessoa decidiu sair. Só ela muda para esse status. |

Resultados do script que **não** mudam a planilha sozinhos: `Ignorar` (alerta de vaga, propaganda, estatística), `Possível golpe` (avisar a pessoa e anotar na observação) e `Indefinido` (ler e decidir).

## Ordem de decisão

Quando um e-mail se encaixa em mais de um status, vale a primeira regra da lista:

1. **Ignorar**: alerta de vagas, "vagas que podem ser do seu interesse", estatística de inscritos.
2. **Não selecionada**: reprovações costumam dizer "próxima etapa" também ("não seguiremos para a próxima etapa"), por isso vêm antes.
3. **Possível golpe**: uma aprovação suspeita nunca deve chegar a "Selecionada".
4. **Entrevista**
5. **Selecionada**
6. **Finalista**
7. **Candidatura incompleta** → Enviada + ação "finalizar"
8. **Em análise** (etapa liberada, avançou de fase)
9. **Mensagem da empresa** → Em análise + ação "ler na plataforma"
10. **Enviada** (confirmação de candidatura)

## Como cada plataforma escreve

### Gupy (`no-reply@gupy.com.br`, `*.gupy.io`)
- A empresa aparece em "Enviado por <Empresa> através da Gupy" e no nome do remetente.
- "Inscrição recebida… mas ainda não finalizou a sua candidatura" = candidatura incompleta.
- "Etapa <nome> desbloqueada" = Em análise + ação (fazer a etapa). Geralmente não tem prazo no e-mail; diga isso.
- O "Etapa 1 de N" do portal é automático: só significa que a candidatura entrou.
- Reprovação costuma vir como "Atualização sobre sua candidatura" com "infelizmente" ou "não seguiremos".

### InfoJobs (`info@infojobs.com.br`)
- "Sua candidatura foi enviada para a empresa X" = Enviada.
- "Você avançou para a próxima fase" = Em análise.
- "Mensagem da empresa" = a empresa escreveu, mas **o conteúdo só aparece no site**. Em análise + ação "ler no site".
- "Como é o perfil dos inscritos", "X tem novas vagas para você" = Ignorar.
- Muitas vagas são de "Empresa confidencial": combine cargo e data para achar a linha.

### InHire (`<empresa>@ses-mail.inhire.app`)
- O retorno chega **só por e-mail**, então esses e-mails são os mais importantes de conferir.
- "Recebemos sua candidatura" ou "sua jornada na <Empresa> começou" = Enviada.

### Digai (`mailer-digai.com`)
- É uma plataforma real de **entrevista feita por IA**, usada por várias empresas. O link pode chegar por e-mail ou WhatsApp.
- Convite ou entrevista feita = Entrevista. Não confunda com golpe só porque usa WhatsApp: a Digai não pede pagamento nem documentos.

### LinkedIn
- `jobalerts-noreply@`, `jobs-noreply@`, "candidate-se" e "vagas que podem ser do seu interesse" = Ignorar.
- Mensagem de recrutador pelo LinkedIn: confira se o perfil é ligado à página oficial da empresa.

### Programas de estágio (Ada, CIEE, Nube e similares)
- Costumam ter fases com datas fixas no e-mail ("1ª fase até 30/11"). Registre o prazo na observação e avise a pessoa.

### E-mail direto de recrutador
- Domínio da empresa (`@empresa.com.br`) é normal.
- E-mail pessoal (`@gmail`, `@outlook`, `@hotmail`) falando em nome de empresa: rode a checagem de golpe antes de qualquer outra coisa.
