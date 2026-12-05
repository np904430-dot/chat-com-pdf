import io

from chat_com_pdf.busca import IndiceBM25, dividir_em_trechos
from chat_com_pdf.exemplo import EXEMPLO_PAGINAS, EXEMPLO_PERGUNTAS, pdf_de_exemplo
from chat_com_pdf.interface import destacar, formatar_resposta, relevancia_relativa, rotulo_fontes
from chat_com_pdf.pdf import ler_paginas


def test_citacao_vira_etiqueta():
    html = formatar_resposta("A bolsa é de R$ 2.500 (p. 3) e o horário (pág. 3, 4).")
    assert '<span class="cita">p. 3</span>' in html
    assert '<span class="cita">p. 3, 4</span>' in html


def test_negrito_e_quebra_de_linha_viram_html():
    html = formatar_resposta("A bolsa é de **R$ 2.500**.\nCom vale-refeição (p. 3).")
    assert "<strong>R$ 2.500</strong>" in html
    assert "<br>" in html
    assert "**" not in html


def test_rotulo_das_fontes_no_singular_e_plural():
    assert rotulo_fontes(1) == "Ver a fonte no documento"
    assert rotulo_fontes(3) == "Ver as 3 fontes no documento"


def test_resposta_do_modelo_e_escapada():
    html = formatar_resposta("<script>alert(1)</script> (p. 2)")
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_destaca_palavra_da_pergunta_ignorando_acento_e_caixa():
    html = destacar("O Estagio paga bem. <b>", "quanto paga o estágio?")
    assert "<mark>Estagio</mark>" in html
    assert "<mark>paga</mark>" in html
    assert "<mark>bem</mark>" not in html
    assert "&lt;b&gt;" in html  # texto do PDF não vira HTML


def test_relevancia_relativa():
    assert relevancia_relativa([2.0, 1.0, 0.0]) == [100, 50, 4]
    assert relevancia_relativa([]) == []


def test_pdf_de_exemplo_tem_acento_e_responde_as_perguntas_prontas():
    paginas = ler_paginas(io.BytesIO(pdf_de_exemplo()))
    assert len(paginas) == len(EXEMPLO_PAGINAS)
    assert "Inteligência" in paginas[0].texto  # acento sobrevive à extração
    indice = IndiceBM25(dividir_em_trechos(paginas))
    for pergunta in EXEMPLO_PERGUNTAS:
        assert indice.buscar(pergunta), f"sem trecho para: {pergunta}"
    assert indice.buscar("Quanto é a bolsa?")[0].trecho.pagina == 3
