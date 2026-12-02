#!/usr/bin/env python3
"""Classifica um e-mail de retorno de candidatura no status da planilha.

Lê o e-mail, descobre de qual plataforma ele veio (Gupy, InfoJobs, InHire...)
e sugere o novo status, se a pessoa precisa fazer algo e até quando.
Também roda o detector de golpe: uma "aprovação" suspeita nunca vira
"Selecionada".

Uso:
    python classificar_retorno.py email.txt
    python classificar_retorno.py email.eml --json
    cat email.txt | python classificar_retorno.py - --remetente no-reply@gupy.com.br

Status possíveis (os mesmos da planilha-modelo):
    Enviada, Em análise, Entrevista, Finalista, Selecionada, Não selecionada
E três resultados que não mudam a planilha sozinhos:
    Ignorar (alerta de vagas, propaganda), Possível golpe, Indefinido
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from comum import (  # noqa: E402
    Mensagem,
    carregar_mensagem,
    configurar_saida_utf8,
    identificar_plataforma,
    normalizar,
    trecho,
)
from detectar_golpe import LIMITE_ALTO, analisar  # noqa: E402

# Remetentes que só mandam alerta de vaga, propaganda ou estatística.
REMETENTES_RUIDO = re.compile(
    r"jobalerts|jobs-noreply|newsletter|news@|marketing|promo|games-discovery|invitations@|messages-noreply"
)

# Regras na ordem em que são testadas: a primeira que casar decide.
# Cada regra: (status, padrões, motivo).
RUIDO = [
    r"vagas? que podem ser do seu interesse",
    r"tem novas vagas para voce|tem novas vagas",
    r"candidate-se (?:agora )?a vaga",
    r"vagas? recomendad",
    r"como e o perfil dos inscritos",
    r"quer saber mais sobre a empresa",
    r"alertas? de vaga",
]

NAO_SELECIONADA = [
    r"nao seguiremos",
    r"nao (?:vamos|iremos) seguir",
    r"nao (?:foi|fora) selecionad",
    r"nao avancou",
    r"optamos por (?:seguir|dar continuidade) com outr",
    r"(?:outro|outros) perfis?",
    r"processo (?:seletivo )?(?:foi )?encerrad",
    r"nao (?:dara|daremos) continuidade",
    r"reprovad",
    r"(?:candidatura|voce) (?:foi )?eliminad",
    r"infelizmente[^.\n]{0,80}(?:candidatura|processo|vaga|etapa)",
]

ENTREVISTA = [
    r"(?:convite|convida-lo|convida-la|convidar voce)[^.\n]{0,60}entrevista",
    r"entrevista[^.\n]{0,60}(?:agendad|marcad|confirmad|dia \d|as \d|horario)",
    r"agendar (?:uma |sua )?entrevista",
    r"(?:bate-papo|conversa) com (?:o|a) (?:time|gestor|gestora|rh|recrutador)",
]

SELECIONADA = [
    r"proposta (?:de emprego|de trabalho|formal)",
    r"(?:voce foi|foi) (?:aprovad|selecionad|contratad)",
    r"comunicar (?:a )?sua aprovacao",
    r"seja bem-vind[oa] (?:ao time|a equipe|a empresa)",
    r"processo admissional",
]

FINALISTA = [r"finalista", r"etapa final", r"ultima etapa"]

INCOMPLETA = [
    r"(?:ainda )?nao finalizou (?:a sua |sua )?candidatura",
    r"falta pouco para finalizar",
    r"finalize (?:a sua |sua )?candidatura",
]

ACAO_PENDENTE = [
    r"teste",
    r"assessment",
    r"mapeamento comportamental",
    r"desafio(?: tecnico)?",
    r"questionario",
    r"avaliacao de habilidades",
    r"(?:etapa|fase)[^.\n]{0,40}(?:desbloquead|liberad|disponivel)",
    r"(?:responda|preencha|realize|conclua|acesse)",
]

EM_ANALISE = [
    r"avancou para a proxima (?:fase|etapa)",
    r"voce avancou",
    r"proxima (?:fase|etapa)",
    r"(?:etapa|fase)[^.\n]{0,40}(?:desbloquead|liberad)",
    r"em analise",
]

MENSAGEM_DA_EMPRESA = [r"te enviou uma mensagem", r"voce tem uma nova mensagem", r"mensagem da empresa"]

ENVIADA = [
    r"candidatura (?:foi )?(?:recebida|enviada|realizada|confirmada)",
    r"inscricao (?:foi )?(?:recebida|realizada|confirmada)",
    r"recebemos (?:a )?sua candidatura",
    r"voce se candidatou",
    r"sua jornada[^.\n]{0,40}comecou",
]

DATA = re.compile(
    r"(?:ate|prazo[:\s]*|dia|data[:\s]*|em)\s*[^.\n]{0,25}?\d{1,2}/\d{1,2}(?:/\d{2,4})?"
    r"(?:\s*(?:as|a partir das)\s*\d{1,2}(?:h|:)\d{0,2})?"
)


@dataclass
class Classificacao:
    status: str
    plataforma: str
    motivo: str
    acao_necessaria: bool = False
    acao: str | None = None
    data_ou_prazo: str | None = None
    risco_golpe: str = "baixo"
    sinais_golpe: list[str] = field(default_factory=list)

    def como_dict(self) -> dict:
        return asdict(self)


def _casa(padroes: list[str], normal: str) -> re.Match | None:
    for padrao in padroes:
        m = re.search(padrao, normal)
        if m:
            return m
    return None


def _data(normal: str, original: str) -> str | None:
    m = DATA.search(normal)
    return re.sub(r"\s+", " ", original[m.start():m.end()]).strip() if m else None


def classificar(msg: Mensagem) -> Classificacao:
    original = msg.texto_completo
    normal = normalizar(original)
    plataforma = identificar_plataforma(msg)

    def resultado(status: str, m: re.Match | None, motivo: str, **extra) -> Classificacao:
        evidencia = f' Trecho: "{trecho(original, m.start(), m.end())}"' if m else ""
        return Classificacao(status=status, plataforma=plataforma, motivo=motivo + evidencia, **extra)

    # 1. Alerta de vaga, propaganda, estatística: não muda a planilha.
    if REMETENTES_RUIDO.search(msg.remetente.lower()):
        return resultado("Ignorar", None, "Remetente de alertas/propaganda.")
    m = _casa(RUIDO, normal)
    if m:
        return resultado("Ignorar", m, "Alerta de vagas ou estatística da plataforma.")

    # 2. Reprovação vem antes de tudo: o texto costuma citar "próxima etapa" também.
    m = _casa(NAO_SELECIONADA, normal)
    if m:
        return resultado("Não selecionada", m, "O e-mail encerra a candidatura.")

    # 3. Golpe: uma aprovação suspeita não pode virar "Selecionada".
    golpe = analisar(msg)
    extra_golpe = {
        "risco_golpe": golpe.nivel,
        "sinais_golpe": [s.descricao for s in golpe.sinais],
    }
    if golpe.pontuacao >= LIMITE_ALTO:
        return resultado(
            "Possível golpe", None,
            f"Risco de golpe {golpe.pontuacao}/100. {golpe.recomendacao}",
            acao_necessaria=True,
            acao="Não pagar nada nem enviar documentos; confirmar pelo canal oficial da empresa.",
            **extra_golpe,
        )

    # 4. Convite de entrevista.
    m = _casa(ENTREVISTA, normal)
    if m:
        return resultado(
            "Entrevista", m, "Convite ou agendamento de entrevista.",
            acao_necessaria=True, acao="Confirmar a entrevista e se preparar.",
            data_ou_prazo=_data(normal, original), **extra_golpe,
        )

    # 5. Aprovação / proposta (já passou pelo filtro de golpe).
    m = _casa(SELECIONADA, normal)
    if m:
        return resultado(
            "Selecionada", m, "Aprovação ou proposta. Confira se veio do domínio da empresa.",
            acao_necessaria=True, acao="Ler a proposta com calma antes de responder.",
            data_ou_prazo=_data(normal, original), **extra_golpe,
        )

    # 6. Etapa final.
    m = _casa(FINALISTA, normal)
    if m:
        return resultado("Finalista", m, "Candidatura na etapa final.", **extra_golpe)

    # 7. Candidatura começada e não terminada.
    m = _casa(INCOMPLETA, normal)
    if m:
        return resultado(
            "Enviada", m, "A candidatura foi começada mas não foi finalizada.",
            acao_necessaria=True, acao="Finalizar a candidatura na plataforma (ou desistir dela).",
            **extra_golpe,
        )

    # 8. Avançou de etapa ou recebeu teste.
    m = _casa(EM_ANALISE, normal)
    if m:
        pendente = _casa(ACAO_PENDENTE, normal)
        return resultado(
            "Em análise", m, "A candidatura avançou ou tem uma etapa liberada.",
            acao_necessaria=bool(pendente),
            acao="Fazer a etapa liberada (teste, questionário ou avaliação)." if pendente else None,
            data_ou_prazo=_data(normal, original), **extra_golpe,
        )

    # 9. Mensagem que só pode ser lida na plataforma (InfoJobs faz isso).
    m = _casa(MENSAGEM_DA_EMPRESA, normal)
    if m:
        return resultado(
            "Em análise", m, "A empresa mandou uma mensagem; o conteúdo fica na plataforma.",
            acao_necessaria=True, acao="Ler a mensagem no site da plataforma.", **extra_golpe,
        )

    # 10. Confirmação de envio.
    m = _casa(ENVIADA, normal)
    if m:
        pendente = re.search(r"(?:fase|etapa)[^.\n]{0,40}(?:liberad|disponivel)|conclua|prazo", normal)
        return resultado(
            "Enviada", m, "Confirmação de candidatura.",
            acao_necessaria=bool(pendente),
            acao="Fazer a etapa liberada antes do prazo." if pendente else None,
            data_ou_prazo=_data(normal, original) if pendente else None,
            **extra_golpe,
        )

    return resultado("Indefinido", None, "Nenhuma regra reconheceu o e-mail; leia e decida.", **extra_golpe)


def _imprimir(c: Classificacao) -> None:
    print(f"Plataforma: {c.plataforma}")
    print(f"Status sugerido: {c.status}")
    print(f"Motivo: {c.motivo}")
    if c.acao_necessaria:
        print(f"Ação: {c.acao}")
    if c.data_ou_prazo:
        print(f"Data/prazo: {c.data_ou_prazo}")
    if c.risco_golpe != "baixo":
        print(f"Risco de golpe: {c.risco_golpe}")
        for s in c.sinais_golpe:
            print(f"  - {s}")


def main(argv: list[str] | None = None) -> int:
    configurar_saida_utf8()
    parser = argparse.ArgumentParser(description="Classifica e-mails de retorno de candidatura.")
    parser.add_argument("arquivo", help="Arquivo .eml ou .txt, ou '-' para ler da entrada padrão")
    parser.add_argument("--remetente", default="", help="E-mail de quem enviou, se não estiver no arquivo")
    parser.add_argument("--assunto", default="", help="Assunto, se não estiver no arquivo")
    parser.add_argument("--json", action="store_true", help="Saída em JSON")
    args = parser.parse_args(argv)

    msg = carregar_mensagem(args.arquivo, args.remetente, args.assunto)
    c = classificar(msg)
    if args.json:
        print(json.dumps(c.como_dict(), ensure_ascii=False, indent=2))
    else:
        _imprimir(c)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
