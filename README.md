# Copiloto de Vagas

[![Testes](https://github.com/Nicolas-Clayton-Parpinelli/copiloto-de-vagas/actions/workflows/testes.yml/badge.svg)](https://github.com/Nicolas-Clayton-Parpinelli/copiloto-de-vagas/actions/workflows/testes.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

Uma **skill para o Claude** e dois **scripts em Python** que ajudam quem procura emprego a se candidatar **melhor, não mais**: avaliar se a vaga vale a pena, acompanhar os retornos sem perder nenhum e não cair em golpe de falsa vaga.

---

## Por que este projeto existe

Ele nasceu na minha própria busca pelo primeiro emprego em TI. Em poucos dias mandei cerca de 30 candidaturas por Gupy, InfoJobs e InHire, e apareceram dois problemas:

1. **Os retornos se perdem.** Cada plataforma avisa de um jeito: um teste liberado na Gupy, uma "mensagem da empresa" que só abre no site da InfoJobs, uma reprovação no meio de dezenas de alertas de vagas.
2. **O golpe chega disfarçado de boa notícia.** Recebi um e-mail de "aprovação" em nome de uma empresa conhecida, mandado de um endereço @outlook.com, sem entrevista nenhuma, exigindo que eu pagasse um "curso obrigatório" pelo WhatsApp e mandasse meus documentos. A vaga nem existia na página oficial de vagas da empresa.

Mandar mais candidaturas não resolve nenhum dos dois. Ferramentas que se candidatam em massa estão inundando os recrutadores, que respondem com filtros mais duros ([Fortune, 2026](https://fortune.com/2026/07/27/greenhouse-ceo-daniel-chait-ai-doom-loop-job-seekers-spam-interview-applications-unemployment/)), e o golpe do falso emprego é um alerta frequente da Febraban ([Agência Brasil, 2026](https://agenciabrasil.ebc.com.br/geral/noticia/2026-05/febraban-alerta-para-golpe-do-falso-emprego)). Por isso este projeto faz o caminho contrário: **a pessoa aprova cada candidatura**, e o Copiloto cuida da triagem, do acompanhamento e da segurança.

## O que ele faz

| Modo | O que você pede | O que você recebe |
|---|---|---|
| **Triagem de vaga** | "Vale a pena me candidatar nessa?" | Veredito (Candidatar / Pular / Verificar), o que bate com seu perfil e o que elimina a vaga (formação exigida, cidade, horário) |
| **Acompanhamento** | "Confere meus e-mails e atualiza a planilha" | A planilha atualizada só onde algo mudou, com observação datada, e um resumo de uma linha por vaga com o que você precisa fazer |
| **Checagem de golpe** | "Isso é golpe?" | Veredito, os sinais encontrados com o trecho de cada um e o próximo passo seguro |

## Exemplo real (anonimizado)

O e-mail de golpe que motivou o projeto, com os dados trocados, passando pelo detector:

```
$ python skill/copiloto-de-vagas/scripts/detectar_golpe.py tests/exemplos/golpe_curso_pago.txt

Risco de golpe: ALTO (100/100)
  +25  Recrutamento feito por um e-mail pessoal (@outlook.com). Empresas usam o próprio domínio ou uma plataforma como Gupy e InfoJobs.
  +40  Pede ou menciona pagamento (curso, taxa, cupom, reembolso, Pix) antes da contratação. Empresa séria não cobra do candidato.
  +15  Manda resolver por WhatsApp/telefone de terceiros como canal exclusivo.
  +10  Anuncia aprovação sem citar entrevista ou etapas que você tenha feito.
  + 5  Saudação genérica ('Prezado(a) candidato(a)') em vez do seu nome.
  +10  Pede 5 tipos de documento pessoal. Com eles dá para abrir contas e fazer empréstimos no seu nome.

Provável golpe. Não pague nada, não envie documentos e não fale com os contatos indicados na mensagem.
Confirme a vaga só pelo canal oficial da empresa (site, página de vagas oficial, telefone do site).
```

E um convite de entrevista passando pelo classificador:

```
$ python skill/copiloto-de-vagas/scripts/classificar_retorno.py tests/exemplos/inhire_entrevista.txt

Plataforma: InHire
Status sugerido: Entrevista
Ação: Confirmar a entrevista e se preparar.
Data/prazo: dia 05/12 às 14h
```

## Como usar

### Opção 1: com o Claude (a skill completa)

A skill ensina o Claude a fazer os três modos, usando o seu e-mail, a sua planilha e, se houver, um navegador. Veja o passo a passo em [docs/instalacao.md](docs/instalacao.md). Em resumo:

- **No Claude (site e app):** compacte a pasta `skill/copiloto-de-vagas` num ZIP e envie em **Customize > Skills > + > Create skill > Upload a skill**. É preciso deixar a execução de código ligada nas configurações.
- **No Claude Code:** copie a pasta `skill/copiloto-de-vagas` para `~/.claude/skills/`.

Depois é só pedir em linguagem normal:

> "Confere meus e-mails dos últimos 2 dias e atualiza minha planilha de candidaturas."
>
> "Recebi esse e-mail dizendo que fui aprovado, mas pedem um curso pago. É golpe?"
>
> "Essa vaga aqui vale a pena pra mim? Estou no técnico e só posso trabalhar remoto."

### Opção 2: só os scripts (sem IA)

Os scripts usam só a biblioteca padrão do Python 3.10+, sem instalar nada.

```bash
# Detector de golpe (aceita .txt, .eml ou texto colado com '-')
python skill/copiloto-de-vagas/scripts/detectar_golpe.py email.txt
python skill/copiloto-de-vagas/scripts/detectar_golpe.py email.eml --dominio empresa.com.br --json

# Classificador de retornos
python skill/copiloto-de-vagas/scripts/classificar_retorno.py email.txt --json
```

Num `.txt`, as primeiras linhas podem trazer `De:` e `Assunto:`, como nos exemplos de `tests/exemplos/`.

## Como funciona

```mermaid
flowchart LR
    A[E-mail ou anúncio] --> B{classificar_retorno.py}
    B -->|alerta, propaganda| I[Ignorar]
    B --> G{detectar_golpe.py}
    G -->|risco alto| P[Possível golpe:<br>avisa e não marca Selecionada]
    G -->|risco baixo ou médio| S[Status sugerido:<br>Enviada, Em análise,<br>Entrevista, Selecionada...]
    S --> C[Claude confere o contexto<br>e atualiza a planilha]
    P --> R[Resumo para a pessoa]
    C --> R
```

Os scripts são **heurísticas explicáveis**: cada decisão vem com o trecho do texto que a provocou, e cada regra está comentada no código. A skill usa esses resultados como ponto de partida e o Claude confere o contexto antes de mexer na planilha. Detalhes, pesos e decisões de projeto em [docs/como-funciona.md](docs/como-funciona.md).

## Estrutura

```
copiloto-de-vagas/
├── skill/copiloto-de-vagas/        # a skill (é esta pasta que se instala)
│   ├── SKILL.md                    # instruções para o Claude: 3 modos e regras de segurança
│   ├── scripts/
│   │   ├── detectar_golpe.py       # pontuação de risco de golpe, com o trecho de cada sinal
│   │   ├── classificar_retorno.py  # e-mail de retorno → status da planilha
│   │   └── comum.py                # leitura de .eml/.txt, normalização de texto
│   ├── references/                 # sinais de golpe, plataformas, buscas de e-mail
│   └── assets/                     # modelo de planilha e de perfil
├── tests/                          # 36 testes com e-mails de exemplo anonimizados
├── docs/                           # como funciona e instalação
└── .github/workflows/testes.yml    # roda os testes a cada push
```

## Testes

```bash
pip install pytest
python -m pytest -v
```

Os e-mails de `tests/exemplos/` cobrem Gupy, InfoJobs, InHire, LinkedIn, programa de estágio, proposta legítima, golpe do curso pago e golpe das tarefas. Quando um caso real é classificado errado, o caminho é acrescentar o exemplo (anonimizado) aos testes e ajustar a regra.

## Limites e cuidados

- **Não se candidata sozinho.** Cada candidatura precisa do OK da pessoa. É uma escolha de projeto, não uma limitação.
- **Não guarda senha nem passa por CAPTCHA.** O login nas plataformas é sempre da própria pessoa.
- **O e-mail é só leitura.** A skill não responde, não apaga e não encaminha nada sem um pedido explícito.
- **Heurística erra.** Golpes novos usam palavras novas, e um e-mail legítimo pode ter um sinal isolado. O detector ajuda a decidir, mas não substitui a confirmação pelo canal oficial da empresa.
- **Seus dados ficam com você.** Nenhum e-mail ou planilha real faz parte deste repositório; os exemplos são fictícios.

## Tecnologias

Python 3 (só biblioteca padrão) · pytest · GitHub Actions · Claude Agent Skills

## Meu papel

Desenvolvido com apoio de IA (Claude). Defini os requisitos e as regras a partir da minha própria busca de emprego, testei com casos reais e estudei o código a fundo para apresentar.

## Licença

[MIT](LICENSE) © 2026 Nicolas Clayton Parpinelli

---

**English summary:** *Copiloto de Vagas* is a Claude Agent Skill plus two dependency-free Python scripts that help job seekers apply better rather than more. It triages job posts against the candidate's profile, tracks application replies from Gupy, InfoJobs, InHire and LinkedIn e-mails into a spreadsheet, and flags fake job offers (upfront fees, personal e-mail recruiters, WhatsApp-only contact, "approval" without an interview) with an explainable risk score. The candidate approves every application, and e-mail access is read-only.
