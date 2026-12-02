import json

import pytest

from classificar_retorno import classificar, main
from comum import Mensagem, carregar_mensagem
from conftest import EXEMPLOS


def classificar_arquivo(nome: str):
    return classificar(carregar_mensagem(str(EXEMPLOS / nome)))


@pytest.mark.parametrize(
    ("arquivo", "status", "plataforma"),
    [
        ("gupy_etapa_teste.txt", "Em análise", "Gupy"),
        ("gupy_reprovacao.txt", "Não selecionada", "Gupy"),
        ("gupy_incompleta.txt", "Enviada", "Gupy"),
        ("inhire_entrevista.txt", "Entrevista", "InHire"),
        ("infojobs_recebida.txt", "Enviada", "InfoJobs"),
        ("infojobs_mensagem.txt", "Em análise", "InfoJobs"),
        ("infojobs_estatistica.txt", "Ignorar", "InfoJobs"),
        ("linkedin_alerta.txt", "Ignorar", "LinkedIn"),
        ("ada_fase_liberada.txt", "Em análise", "Ada"),
        ("proposta_legitima.txt", "Selecionada", "empresareal.com.br"),
        ("golpe_curso_pago.txt", "Possível golpe", "E-mail pessoal"),
        ("golpe_tarefas.txt", "Possível golpe", "E-mail pessoal"),
    ],
)
def test_status_por_tipo_de_email(arquivo, status, plataforma):
    c = classificar_arquivo(arquivo)
    assert c.status == status
    assert c.plataforma == plataforma


def test_golpe_nunca_vira_selecionada():
    c = classificar_arquivo("golpe_curso_pago.txt")
    assert c.status != "Selecionada"
    assert c.acao_necessaria
    assert c.risco_golpe == "alto"


def test_teste_liberado_pede_acao():
    c = classificar_arquivo("gupy_etapa_teste.txt")
    assert c.acao_necessaria
    assert "etapa" in c.acao.lower()


def test_entrevista_traz_data_e_hora():
    c = classificar_arquivo("inhire_entrevista.txt")
    assert c.data_ou_prazo == "dia 05/12 às 14h"


def test_prazo_da_fase_e_extraido():
    c = classificar_arquivo("ada_fase_liberada.txt")
    assert "30/11/2026" in c.data_ou_prazo


def test_reprovacao_vence_mesmo_citando_proxima_etapa():
    msg = Mensagem(
        remetente="no-reply@gupy.com.br",
        corpo="Infelizmente não seguiremos com sua candidatura para a próxima etapa.",
    )
    assert classificar(msg).status == "Não selecionada"


def test_candidatura_incompleta_pede_para_finalizar():
    c = classificar_arquivo("gupy_incompleta.txt")
    assert c.acao_necessaria
    assert "finalizar" in c.acao.lower()


def test_email_desconhecido_fica_indefinido():
    msg = Mensagem(remetente="amigo@empresa.com.br", corpo="Bom dia! Tudo certo para o almoço?")
    assert classificar(msg).status == "Indefinido"


def test_linha_de_comando_em_json(capsys):
    main([str(EXEMPLOS / "gupy_reprovacao.txt"), "--json"])
    saida = json.loads(capsys.readouterr().out)
    assert saida["status"] == "Não selecionada"
    assert saida["plataforma"] == "Gupy"
