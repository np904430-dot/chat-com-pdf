import pytest

from chat_com_pdf.busca import IndiceBM25, dividir_em_trechos, normalizar
from chat_com_pdf.pdf import Pagina


def test_normalizar_tira_acento_maiuscula_e_stopwords():
    assert normalizar("A Programação em Python é ÓTIMA!") == ["programacao", "python", "otima"]


def test_pergunta_com_acento_acha_texto_sem_acento():
    trechos = dividir_em_trechos(
        [
            Pagina(1, "O estagio exige Python e SQL."),
            Pagina(2, "A cantina abre as oito horas."),
        ]
    )
    melhor = IndiceBM25(trechos).buscar("Quais requisitos do estágio?")[0]
    assert melhor.trecho.pagina == 1


def test_trecho_mais_relevante_vem_primeiro():
    paginas = [
        Pagina(1, "Introducao geral sobre o curso e a faculdade."),
        Pagina(2, "RAG combina busca de trechos com geracao de texto por um modelo de linguagem."),
        Pagina(3, "O modelo de linguagem gera texto. Tambem fala de faculdade."),
    ]
    resultados = IndiceBM25(dividir_em_trechos(paginas)).buscar("o que e RAG e busca de trechos")
    assert [r.trecho.pagina for r in resultados][0] == 2
    assert all(a.pontuacao >= b.pontuacao for a, b in zip(resultados, resultados[1:]))


def test_pergunta_sem_palavras_em_comum_nao_traz_nada():
    trechos = dividir_em_trechos([Pagina(1, "Python e SQL.")])
    assert IndiceBM25(trechos).buscar("futebol") == []
    assert IndiceBM25(trechos).buscar("o que é?") == []


def test_trechos_com_sobreposicao_mantem_a_pagina():
    texto = " ".join(f"palavra{i}" for i in range(400))
    trechos = dividir_em_trechos([Pagina(7, texto)], palavras_por_trecho=180, sobreposicao=40)
    assert len(trechos) == 3
    assert {t.pagina for t in trechos} == {7}
    # o fim de um trecho reaparece no começo do seguinte
    assert trechos[0].texto.split()[-40:] == trechos[1].texto.split()[:40]
    # nenhuma palavra se perde
    assert trechos[-1].texto.split()[-1] == "palavra399"


def test_sobreposicao_maior_que_trecho_da_erro():
    with pytest.raises(ValueError):
        dividir_em_trechos([Pagina(1, "a b c")], palavras_por_trecho=10, sobreposicao=10)
