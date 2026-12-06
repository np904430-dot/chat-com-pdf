"""Testa a tela de verdade (sem navegador) com o AppTest do Streamlit. Não chama a API."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from chat_com_pdf import limites, resposta
from chat_com_pdf.resposta import Resposta

APP = str(Path(__file__).parent.parent / "app.py")


@pytest.fixture
def app(monkeypatch):
    chamadas = []

    def responder_falso(pergunta, resultados, cliente=None):
        chamadas.append(pergunta)
        return Resposta("A bolsa é de **R$ 2.500** (p. 3).", paginas=[3])

    monkeypatch.setattr(resposta, "responder", responder_falso)
    monkeypatch.setattr(limites, "LIMITE_POR_VISITANTE", 1)
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    return at, chamadas


def textos(at):
    return " ".join(m.value for m in at.markdown)


def test_tela_inicial_tem_os_passos_e_o_botao_de_exemplo(app):
    at, _ = app
    assert "Envie o PDF" in textos(at)
    assert any(b.label == "Testar agora com um PDF de exemplo" for b in at.button)


def test_pergunta_no_exemplo_e_limite_por_visitante(app):
    at, chamadas = app
    next(b for b in at.button if b.label == "Testar agora com um PDF de exemplo").click().run()
    assert "vaga_estagio_ia_exemplo.pdf" in textos(at)

    at.chat_input[0].set_value("Quanto é a bolsa?").run()
    assert chamadas == ["Quanto é a bolsa?"]
    assert '<span class="cita">p. 3</span>' in textos(at)

    at.chat_input[0].set_value("Quais são os requisitos?").run()
    assert chamadas == ["Quanto é a bolsa?"]  # a 2ª pergunta não chega na API
    assert "limite de 1 perguntas" in textos(at)
