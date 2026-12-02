import json
from email.message import EmailMessage

import pytest

from comum import Mensagem, carregar_mensagem, ler_eml
from conftest import EXEMPLOS
from detectar_golpe import analisar, main


def carregar(nome: str) -> Mensagem:
    return carregar_mensagem(str(EXEMPLOS / nome))


def codigos(resultado) -> set[str]:
    return {s.codigo for s in resultado.sinais}


def test_golpe_do_curso_pago_e_risco_alto():
    resultado = analisar(carregar("golpe_curso_pago.txt"))
    assert resultado.nivel == "alto"
    assert {
        "remetente_email_pessoal",
        "pagamento_antes_da_contratacao",
        "canal_externo",
        "aprovacao_sem_processo",
        "pedido_de_documentos",
    } <= codigos(resultado)


def test_golpe_das_tarefas_e_risco_alto():
    resultado = analisar(carregar("golpe_tarefas.txt"))
    assert resultado.nivel == "alto"
    assert {"ganho_facil", "link_encurtado", "pagamento_antes_da_contratacao"} <= codigos(resultado)


@pytest.mark.parametrize(
    "arquivo",
    [
        "gupy_etapa_teste.txt",
        "gupy_reprovacao.txt",
        "inhire_entrevista.txt",
        "infojobs_recebida.txt",
        "ada_fase_liberada.txt",
        "proposta_legitima.txt",
    ],
)
def test_mensagens_legitimas_tem_risco_baixo(arquivo):
    assert analisar(carregar(arquivo)).nivel == "baixo"


def test_beneficio_de_reembolso_e_nome_pix_nao_contam_como_cobranca():
    resultado = analisar(carregar("vaga_legitima_beneficios.txt"))
    assert "pagamento_antes_da_contratacao" not in codigos(resultado)


def test_exame_pago_pela_empresa_nao_e_cobranca():
    msg = Mensagem(corpo="O exame admissional é agendado e pago pela empresa.")
    assert "pagamento_antes_da_contratacao" not in codigos(analisar(msg))


def test_dominio_diferente_do_oficial():
    msg = Mensagem(
        remetente="RH <rh@empresa-exemplo-vagas.com>",
        corpo="Você foi aprovado no processo seletivo da Empresa Exemplo.",
    )
    resultado = analisar(msg, empresa="Empresa Exemplo", dominio_oficial="empresaexemplo.com.br")
    assert "dominio_diferente_do_oficial" in codigos(resultado)


def test_subdominio_oficial_nao_e_suspeito():
    msg = Mensagem(
        remetente="Suporte <suporte.zendesk@empresaexemplo.com.br>",
        corpo="Recebemos sua mensagem sobre o processo seletivo.",
    )
    resultado = analisar(msg, dominio_oficial="empresaexemplo.com.br")
    assert "dominio_diferente_do_oficial" not in codigos(resultado)


def test_plataforma_de_recrutamento_nao_e_email_pessoal():
    msg = Mensagem(remetente="no-reply@gupy.com.br", corpo="Recebemos sua candidatura para a vaga.")
    assert "remetente_email_pessoal" not in codigos(analisar(msg))


def test_cada_sinal_traz_o_trecho_que_o_disparou():
    resultado = analisar(carregar("golpe_curso_pago.txt"))
    for sinal in resultado.sinais:
        assert sinal.trecho.strip()


def test_le_arquivo_eml(tmp_path):
    email = EmailMessage()
    email["From"] = "Vagas <vagas.rapidas2026@gmail.com>"
    email["Subject"] = "Vaga home office"
    email.set_content("Vaga de avaliador. Pague a taxa de cadastro via Pix para liberar o acesso.")
    msg = ler_eml(bytes(email))
    assert msg.remetente.endswith("<vagas.rapidas2026@gmail.com>")
    assert analisar(msg).nivel in {"medio", "alto"}


def test_linha_de_comando_em_json(capsys):
    main([str(EXEMPLOS / "golpe_curso_pago.txt"), "--json"])
    saida = json.loads(capsys.readouterr().out)
    assert saida["nivel"] == "alto"
    assert 0 <= saida["pontuacao"] <= 100
