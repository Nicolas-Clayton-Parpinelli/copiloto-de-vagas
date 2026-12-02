#!/usr/bin/env python3
"""Procura sinais de golpe de falsa vaga em um e-mail ou mensagem.

É uma heurística explicável: cada sinal encontrado soma pontos e vem com o
trecho do texto que o disparou. Não substitui a confirmação pelo canal
oficial da empresa.

Uso:
    python detectar_golpe.py mensagem.txt
    python detectar_golpe.py mensagem.eml --json
    python detectar_golpe.py mensagem.txt --empresa "Empresa X" --dominio empresax.com.br
    cat mensagem.txt | python detectar_golpe.py -

Num .txt, as primeiras linhas podem trazer "De: ..." e "Assunto: ...".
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
    PLATAFORMAS,
    PROVEDORES_PESSOAIS,
    Mensagem,
    carregar_mensagem,
    configurar_saida_utf8,
    dominio_pertence,
    normalizar,
    trecho,
)

# Faixas de pontuação -> nível de risco.
LIMITE_MEDIO = 25
LIMITE_ALTO = 50

# Palavras que mostram que a mensagem fala de vaga/processo seletivo.
CONTEXTO_VAGA = re.compile(
    r"vaga|processo seletivo|recrutamento|candidat|contratac|admiss|entrevista|curriculo"
)

# Cada padrão é procurado no texto normalizado (minúsculas, sem acento).
# Os padrões exigem contexto de cobrança para não confundir com benefícios
# legítimos ("reembolso de medicamentos") ou com o nome de produtos ("time de Pix").
PAGAMENTO = [
    r"curso (?:\w+ ){0,3}obrigatori",
    r"(?:capacitacao|treinamento|curso)[^.\n]{0,60}(?:pago|pagamento|investimento|valor)",
    r"taxa (?:de )?(?:inscricao|cadastro|adesao|administrativa|matricula)",
    r"(?:valor|investimento|investid|pagamento|curso|taxa)[^.\n]{0,60}reembols",
    r"(?:pague|pagar|pagamento|transfira|envie|enviar|via|por)\s+(?:um\s+|o\s+)?pix|chave pix",
    r"(?:pagar|pague|emitir) (?:o |um )?boleto|boleto (?:da|do|de) (?:taxa|curso|inscricao|matricula)",
    r"cupom(?: de desconto)?",
    r"pagamento (?:antecipado|previo|da taxa|do curso)",
    r"(?:uniforme|kit|cracha|exame)[^.\n]{0,40}(?:pago|pagar|custo|valor)",
    r"matricula (?:no|do) curso",
]

CANAL_EXTERNO = [
    r"whats\s?app",
    r"wa\.me/",
    r"telegram",
    r"\(?\b\d{2}\)?\s?9\d{4}[-\s]?\d{4}\b",
]
EXCLUSIVIDADE = r"exclusivamente|somente|apenas|unico canal|deve(?:ra)? ser realizad"

APROVACAO = [
    r"comunicar (?:a )?sua aprovacao",
    r"voce foi (?:aprovad|selecionad|contratad)",
    r"(?:aprovado|aprovada|selecionado|selecionada)\(?a?\)? (?:no|para o|para a) (?:processo|vaga)",
    r"sua aprovacao no processo",
    r"parabens[^.\n]{0,40}(?:aprovad|selecionad|conquista)",
]
ETAPAS_REAIS = r"entrevista (?:realizada|que fizemos|com voce)|apos (?:a|sua) entrevista|nas etapas anteriores"

SAUDACAO_GENERICA = [r"prezad[oa]\s*\(?[oa]?\)?\s*candidat", r"car[oa]\s*\(?[oa]?\)?\s*candidat"]

DOCUMENTOS = [
    r"\bcpf\b",
    r"\brg\b|documento de identidade",
    r"carteira de trabalho|\bctps\b",
    r"titulo de eleitor",
    r"comprovante de residencia",
    r"dados bancarios|conta bancaria",
    r"certidao de (?:nascimento|casamento)",
    r"selfie|foto (?:do|segurando) (?:rosto|documento)",
]

URGENCIA = [
    r"vagas? limitadas?",
    r"ultimas vagas",
    r"\burgente\b",
    r"ainda hoje",
    r"nas proximas \d+ ?h",
    r"imediatamente",
]

GANHO_FACIL = [
    r"renda extra",
    r"ganhe (?:ate )?r\$",
    r"ganhos? de ate",
    r"tarefas simples",
    r"(?:curtir|avaliar|assistir) (?:videos|produtos|posts)",
    r"sem experiencia[^.\n]{0,40}r\$ ?\d",
]

LINK_ENCURTADO = [r"bit\.ly/", r"tinyurl\.com/", r"cutt\.ly/", r"encurtador", r"t\.co/"]


@dataclass
class Sinal:
    codigo: str
    peso: int
    descricao: str
    trecho: str


@dataclass
class Resultado:
    pontuacao: int
    nivel: str
    recomendacao: str
    sinais: list[Sinal] = field(default_factory=list)

    def como_dict(self) -> dict:
        return asdict(self)


# Logo depois de um achado de pagamento, isto mostra que quem paga é a empresa.
PAGO_PELA_EMPRESA = re.compile(
    r"^[^.\n]{0,30}(?:pel[oa] (?:empresa|empregador|contratante)|sem (?:custo|onus|cobranca)|gratuit)"
)


def _procurar(
    padroes: list[str], normal: str, original: str, excecao: re.Pattern | None = None
) -> list[str]:
    """Devolve um trecho do original para cada padrão encontrado.

    Com `excecao`, ignora o achado quando o texto logo depois dele casa com ela.
    """
    achados = []
    for padrao in padroes:
        for m in re.finditer(padrao, normal):
            if excecao and excecao.search(normal[m.end():]):
                continue
            achados.append(trecho(original, m.start(), m.end()))
            break
    return achados


def analisar(msg: Mensagem, empresa: str = "", dominio_oficial: str = "") -> Resultado:
    original = msg.texto_completo
    normal = normalizar(original)
    dominio = msg.dominio_remetente
    sinais: list[Sinal] = []

    fala_de_vaga = bool(CONTEXTO_VAGA.search(normal)) or bool(empresa)
    eh_plataforma = any(chave in dominio for chave in PLATAFORMAS)

    # 1. Remetente que não é da empresa nem de uma plataforma de recrutamento.
    if dominio and not eh_plataforma:
        if dominio_oficial and not dominio_pertence(dominio, dominio_oficial):
            sinais.append(Sinal(
                "dominio_diferente_do_oficial", 25,
                f"O e-mail veio de @{dominio}, não do domínio oficial @{dominio_oficial}.",
                msg.remetente,
            ))
        elif dominio in PROVEDORES_PESSOAIS and fala_de_vaga:
            sinais.append(Sinal(
                "remetente_email_pessoal", 25,
                f"Recrutamento feito por um e-mail pessoal (@{dominio}). Empresas usam o "
                "próprio domínio ou uma plataforma como Gupy e InfoJobs.",
                msg.remetente,
            ))

    # 2. Pedido de dinheiro antes da contratação: o sinal mais forte de todos.
    pagamentos = _procurar(PAGAMENTO, normal, original, excecao=PAGO_PELA_EMPRESA)
    if pagamentos:
        peso = min(45, 30 + 5 * (len(pagamentos) - 1))
        sinais.append(Sinal(
            "pagamento_antes_da_contratacao", peso,
            "Pede ou menciona pagamento (curso, taxa, cupom, reembolso, Pix) antes da "
            "contratação. Empresa séria não cobra do candidato.",
            pagamentos[0],
        ))

    # 3. Conversa levada para WhatsApp/Telegram, principalmente como canal exclusivo.
    canais = _procurar(CANAL_EXTERNO, normal, original)
    if canais:
        exclusivo = bool(re.search(EXCLUSIVIDADE, normal))
        sinais.append(Sinal(
            "canal_externo", 15 if exclusivo else 8,
            "Manda resolver por WhatsApp/telefone de terceiros"
            + (" como canal exclusivo." if exclusivo else "."),
            canais[0],
        ))

    # 4. "Aprovado" sem ter passado por entrevista ou etapas.
    aprovacoes = _procurar(APROVACAO, normal, original)
    if aprovacoes and not re.search(ETAPAS_REAIS, normal):
        sinais.append(Sinal(
            "aprovacao_sem_processo", 10,
            "Anuncia aprovação sem citar entrevista ou etapas que você tenha feito.",
            aprovacoes[0],
        ))

    # 5. Saudação genérica numa suposta aprovação pessoal.
    saudacoes = _procurar(SAUDACAO_GENERICA, normal, original)
    if saudacoes:
        sinais.append(Sinal(
            "saudacao_generica", 5,
            "Saudação genérica ('Prezado(a) candidato(a)') em vez do seu nome.",
            saudacoes[0],
        ))

    # 6. Lista de documentos pessoais (só pesa junto com outros sinais).
    documentos = _procurar(DOCUMENTOS, normal, original)
    if len(documentos) >= 2:
        sinais.append(Sinal(
            "pedido_de_documentos", 10,
            f"Pede {len(documentos)} tipos de documento pessoal. Com eles dá para abrir "
            "contas e fazer empréstimos no seu nome.",
            documentos[0],
        ))

    # 7. Pressa artificial.
    urgencias = _procurar(URGENCIA, normal, original)
    if urgencias:
        sinais.append(Sinal(
            "urgencia", 5, "Cria pressa para você agir sem pensar.", urgencias[0],
        ))

    # 8. Promessa de dinheiro fácil (golpe das tarefas).
    ganhos = _procurar(GANHO_FACIL, normal, original)
    if ganhos:
        sinais.append(Sinal(
            "ganho_facil", 20,
            "Promete dinheiro fácil ou tarefas simples pagas: padrão do golpe das tarefas.",
            ganhos[0],
        ))

    # 9. Link encurtado esconde o destino real.
    links = _procurar(LINK_ENCURTADO, normal, original)
    if links:
        sinais.append(Sinal(
            "link_encurtado", 10, "Usa link encurtado, que esconde o site de destino.",
            links[0],
        ))

    pontuacao = min(100, sum(s.peso for s in sinais))
    if pontuacao >= LIMITE_ALTO:
        nivel = "alto"
        recomendacao = (
            "Provável golpe. Não pague nada, não envie documentos e não fale com os "
            "contatos indicados na mensagem. Confirme a vaga só pelo canal oficial da "
            "empresa (site, página de vagas oficial, telefone do site)."
        )
    elif pontuacao >= LIMITE_MEDIO:
        nivel = "medio"
        recomendacao = (
            "Suspeito. Antes de responder, confirme se a vaga existe na página oficial "
            "de vagas da empresa e se o recrutador usa o e-mail da empresa."
        )
    else:
        nivel = "baixo"
        recomendacao = (
            "Nenhum sinal forte de golpe. Isso não garante que a vaga é real: na dúvida, "
            "confirme pelo canal oficial."
        )
    return Resultado(pontuacao, nivel, recomendacao, sinais)


def _imprimir(resultado: Resultado) -> None:
    rotulo = {"alto": "ALTO", "medio": "MÉDIO", "baixo": "BAIXO"}[resultado.nivel]
    print(f"Risco de golpe: {rotulo} ({resultado.pontuacao}/100)")
    for s in resultado.sinais:
        print(f"  +{s.peso:>2}  {s.descricao}")
        print(f"        trecho: \"{s.trecho}\"")
    print(f"\n{resultado.recomendacao}")


def main(argv: list[str] | None = None) -> int:
    configurar_saida_utf8()
    parser = argparse.ArgumentParser(description="Detecta sinais de golpe de falsa vaga.")
    parser.add_argument("arquivo", help="Arquivo .eml ou .txt, ou '-' para ler da entrada padrão")
    parser.add_argument("--remetente", default="", help="E-mail de quem enviou, se não estiver no arquivo")
    parser.add_argument("--assunto", default="", help="Assunto, se não estiver no arquivo")
    parser.add_argument("--empresa", default="", help="Empresa que a mensagem diz representar")
    parser.add_argument("--dominio", default="", help="Domínio oficial da empresa, ex.: empresa.com.br")
    parser.add_argument("--json", action="store_true", help="Saída em JSON")
    args = parser.parse_args(argv)

    msg = carregar_mensagem(args.arquivo, args.remetente, args.assunto)
    resultado = analisar(msg, empresa=args.empresa, dominio_oficial=args.dominio)

    if args.json:
        print(json.dumps(resultado.como_dict(), ensure_ascii=False, indent=2))
    else:
        _imprimir(resultado)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
