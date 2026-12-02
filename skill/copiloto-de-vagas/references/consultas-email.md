# Buscas prontas para conferir retornos

Ajuste o período (`newer_than:2d`) e acrescente os nomes das empresas da planilha entre as chaves `{ }`. Depois da busca, **abra a conversa inteira** de cada resultado relevante: a prévia mostra só parte das mensagens e pode esconder a mais nova.

## Gmail

Retornos das plataformas e palavras-chave de processo seletivo:

```
newer_than:2d -in:sent {from:gupy from:infojobs from:inhire from:digai from:catho candidatura "processo seletivo" etapa entrevista teste feedback "não seguiremos" aprovado aprovada}
```

Retornos que mencionam as empresas da planilha (troque pelos nomes reais):

```
newer_than:2d -in:sent {"Empresa A" "Empresa B" "Empresa C"}
```

Respostas a currículos enviados direto para recrutadores:

```
newer_than:3d -in:sent {from:recrutador1@exemplo.com from:recrutador2@exemplo.com}
```

Não esqueça o spam (alguns retornos legítimos caem lá):

```
in:spam newer_than:3d
```

Para tirar o ruído da busca, acrescente `-from:jobalerts-noreply@linkedin.com -category:promotions`.

## Outlook (Microsoft 365 / Outlook.com)

A busca do Outlook usa `OR` em vez das chaves. Escolha o período no filtro de data da própria caixa de pesquisa:

```
from:gupy OR from:infojobs OR from:inhire OR from:digai OR candidatura OR "processo seletivo" OR entrevista
```

## O que ignorar sem abrir

- Alertas de vagas recomendadas (LinkedIn, InfoJobs, Indeed).
- "Como é o perfil dos inscritos" (InfoJobs).
- Newsletters de cursos e plataformas de ensino.
- Propaganda em geral.

Esses e-mails não mudam nada na planilha e não precisam aparecer no resumo.
