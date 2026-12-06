from datetime import date

from chat_com_pdf import limites
from chat_com_pdf.limites import ContadorDiario


def test_contador_para_no_limite():
    c = ContadorDiario(limite=2, hoje=lambda: date(2026, 12, 5))
    assert c.tentar() and c.tentar()
    assert not c.tentar()
    assert c.restantes == 0


def test_contador_zera_no_dia_seguinte():
    dia = [date(2026, 12, 5)]
    c = ContadorDiario(limite=1, hoje=lambda: dia[0])
    assert c.tentar()
    assert not c.tentar()
    dia[0] = date(2026, 12, 6)
    assert c.restantes == 1
    assert c.tentar()


def test_pdf_grande_demais():
    assert not limites.pdf_grande_demais(limites.MAX_MB * 1024 * 1024)
    assert limites.pdf_grande_demais(limites.MAX_MB * 1024 * 1024 + 1)
