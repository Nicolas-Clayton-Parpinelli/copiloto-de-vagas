"""Funções compartilhadas pelos scripts do Copiloto de Vagas.

Só usa a biblioteca padrão do Python, para rodar em qualquer lugar sem instalar nada.
"""

from __future__ import annotations

import email
import html
import re
import sys
import unicodedata
from dataclasses import dataclass
from email import policy
from pathlib import Path

# Provedores de e-mail gratuitos: empresa de verdade não recruta por eles.
PROVEDORES_PESSOAIS = {
    "gmail.com",
    "googlemail.com",
    "outlook.com",
    "outlook.com.br",
    "hotmail.com",
    "hotmail.com.br",
    "live.com",
    "msn.com",
    "yahoo.com",
    "yahoo.com.br",
    "icloud.com",
    "bol.com.br",
    "uol.com.br",
    "terra.com.br",
    "ig.com.br",
    "proton.me",
    "protonmail.com",
}

# Plataformas de recrutamento conhecidas (domínio -> nome exibido).
PLATAFORMAS = {
    "gupy.io": "Gupy",
    "gupy.com.br": "Gupy",
    "infojobs.com.br": "InfoJobs",
    "inhire.app": "InHire",
    "digai": "Digai",
    "linkedin.com": "LinkedIn",
    "ada.tech": "Ada",
    "catho.com.br": "Catho",
    "vagas.com.br": "Vagas.com",
    "indeed.com": "Indeed",
    "solides.com.br": "Sólides",
    "kenoby.com": "Kenoby",
    "greenhouse.io": "Greenhouse",
    "lever.co": "Lever",
}


@dataclass
class Mensagem:
    """Um e-mail (ou texto colado) pronto para análise."""

    remetente: str = ""
    assunto: str = ""
    corpo: str = ""

    @property
    def texto_completo(self) -> str:
        return f"{self.assunto}\n{self.corpo}"

    @property
    def dominio_remetente(self) -> str:
        endereco = extrair_endereco(self.remetente)
        return endereco.split("@", 1)[1].lower() if "@" in endereco else ""


def normalizar(texto: str) -> str:
    """Minúsculas e sem acentos, mantendo o mesmo tamanho do texto original.

    Manter o tamanho permite usar a posição de um achado no texto normalizado
    para recortar o trecho correspondente no texto original.
    """
    return "".join(unicodedata.normalize("NFD", c)[0] for c in texto).lower()


def trecho(original: str, inicio: int, fim: int, margem: int = 40) -> str:
    """Recorta um pedaço legível do texto original em volta de um achado."""
    a = max(0, inicio - margem)
    b = min(len(original), fim + margem)
    pedaco = re.sub(r"\s+", " ", original[a:b]).strip()
    prefixo = "…" if a > 0 else ""
    sufixo = "…" if b < len(original) else ""
    return f"{prefixo}{pedaco}{sufixo}"


def extrair_endereco(remetente: str) -> str:
    """'Fulana <fulana@exemplo.com>' -> 'fulana@exemplo.com'."""
    achado = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", remetente or "")
    return achado.group(0).lower() if achado else ""


def dominio_pertence(dominio: str, oficial: str) -> bool:
    """True se `dominio` é o domínio oficial ou um subdomínio dele."""
    dominio, oficial = dominio.lower().strip("."), oficial.lower().strip(".")
    return dominio == oficial or dominio.endswith("." + oficial)


def identificar_plataforma(msg: Mensagem) -> str:
    dominio = msg.dominio_remetente
    for chave, nome in PLATAFORMAS.items():
        if chave in dominio:
            return nome
    if dominio in PROVEDORES_PESSOAIS:
        return "E-mail pessoal"
    if dominio:
        return dominio
    # Sem remetente: tenta pelo texto (ex.: "Enviado por X através da Gupy").
    texto = normalizar(msg.texto_completo)
    for chave, nome in PLATAFORMAS.items():
        if normalizar(nome) in texto:
            return nome
    return "Desconhecida"


def _html_para_texto(conteudo: str) -> str:
    conteudo = re.sub(r"(?is)<(script|style).*?</\1>", " ", conteudo)
    conteudo = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</tr>", "\n", conteudo)
    conteudo = re.sub(r"<[^>]+>", " ", conteudo)
    return html.unescape(conteudo)


def ler_eml(dados: bytes) -> Mensagem:
    msg = email.message_from_bytes(dados, policy=policy.default)
    corpo = ""
    parte = msg.get_body(preferencelist=("plain", "html"))
    if parte is not None:
        corpo = parte.get_content()
        if parte.get_content_type() == "text/html":
            corpo = _html_para_texto(corpo)
    return Mensagem(
        remetente=str(msg.get("From", "")),
        assunto=str(msg.get("Subject", "")),
        corpo=corpo,
    )


_CABECALHOS = {
    "de": "remetente",
    "from": "remetente",
    "remetente": "remetente",
    "assunto": "assunto",
    "subject": "assunto",
}


def ler_texto(texto: str) -> Mensagem:
    """Lê um texto colado. Linhas iniciais 'De:' e 'Assunto:' viram cabeçalhos."""
    msg = Mensagem()
    linhas = texto.splitlines()
    i = 0
    while i < len(linhas):
        achado = re.match(r"^\s*([A-Za-zçÇ]+)\s*:\s*(.*)$", linhas[i])
        campo = _CABECALHOS.get(normalizar(achado.group(1))) if achado else None
        if not campo:
            break
        setattr(msg, campo, achado.group(2).strip())
        i += 1
    msg.corpo = "\n".join(linhas[i:]).strip()
    return msg


def carregar_mensagem(caminho: str, remetente: str = "", assunto: str = "") -> Mensagem:
    """Carrega de um arquivo .eml, de um .txt ou da entrada padrão ('-')."""
    if caminho == "-":
        dados = sys.stdin.buffer.read()
        nome = ""
    else:
        arquivo = Path(caminho)
        dados = arquivo.read_bytes()
        nome = arquivo.name.lower()

    if nome.endswith(".eml"):
        msg = ler_eml(dados)
    else:
        msg = ler_texto(dados.decode("utf-8", errors="replace"))

    if remetente:
        msg.remetente = remetente
    if assunto:
        msg.assunto = assunto
    return msg


def configurar_saida_utf8() -> None:
    """Evita erro de acentuação ao imprimir no terminal do Windows."""
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")
