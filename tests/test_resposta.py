"""Testes da geração de resposta. Nenhum deles chama a API de verdade."""

from types import SimpleNamespace

from chat_com_pdf.busca import Resultado, Trecho
from chat_com_pdf.resposta import montar_mensagem, responder

RESULTADOS = [
    Resultado(Trecho(pagina=2, texto="O estagio exige Python."), 1.5),
    Resultado(Trecho(pagina=5, texto="Bolsa de <R$ 2.000> & beneficios."), 0.9),
]


class ClienteFalso:
    """Imita o cliente da Anthropic e guarda o que recebeu."""

    def __init__(self, conteudo, stop_reason="end_turn"):
        self.recebido = None
        resposta = SimpleNamespace(content=conteudo, stop_reason=stop_reason)

        def create(**kwargs):
            self.recebido = kwargs
            return resposta

        self.beta = SimpleNamespace(messages=SimpleNamespace(create=create))


def texto(t):
    return SimpleNamespace(type="text", text=t)


def test_mensagem_marca_pagina_e_escapa_o_texto_do_pdf():
    mensagem = montar_mensagem("Quanto paga?", RESULTADOS)
    assert '<trecho pagina="2">' in mensagem
    assert "&lt;R$ 2.000&gt; &amp;" in mensagem  # texto do PDF não fecha a tag por engano
    assert mensagem.endswith("Pergunta: Quanto paga?")


def test_resposta_junta_os_blocos_de_texto_e_ignora_os_outros():
    cliente = ClienteFalso([SimpleNamespace(type="thinking", thinking=""), texto("Exige Python (p. 2).")])
    resposta = responder("O que exige?", RESULTADOS, cliente)
    assert resposta.texto == "Exige Python (p. 2)."
    assert not resposta.erro
    assert resposta.paginas == [2, 5]
    assert cliente.recebido["fallbacks"] == "default"
    assert "temperature" not in cliente.recebido


def test_recusa_vira_aviso_e_nao_quebra():
    resposta = responder("?", RESULTADOS, ClienteFalso([], stop_reason="refusal"))
    assert resposta.erro


def test_sem_trechos_nem_chama_o_modelo():
    cliente = ClienteFalso([texto("nao devia")])
    resposta = responder("futebol", [], cliente)
    assert cliente.recebido is None
    assert "Não achei" in resposta.texto


def test_sem_credencial_mostra_aviso_amigavel(monkeypatch):
    for nome in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(nome, raising=False)
    # endereço local fechado: garante que nada sai da máquina durante o teste
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "http://127.0.0.1:9")
    resposta = responder("O que exige?", RESULTADOS)
    assert resposta.erro
    assert resposta.texto  # uma mensagem, não um traceback
