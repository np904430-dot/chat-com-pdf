import io

import pytest

from chat_com_pdf.pdf import PdfInvalido, PdfSemTexto, ler_paginas


def test_le_paginas_e_ignora_pagina_vazia(pdf_factory):
    pdf = pdf_factory(["Primeira pagina sobre Python", "", "Terceira pagina sobre SQL"])
    paginas = ler_paginas(io.BytesIO(pdf))
    assert [p.numero for p in paginas] == [1, 3]
    assert "Python" in paginas[0].texto
    assert "SQL" in paginas[1].texto


def test_pdf_sem_texto_da_aviso_claro(pdf_factory):
    with pytest.raises(PdfSemTexto, match="OCR"):
        ler_paginas(io.BytesIO(pdf_factory(["", ""])))


def test_arquivo_que_nao_e_pdf_da_aviso_claro():
    with pytest.raises(PdfInvalido):
        ler_paginas(io.BytesIO(b"isso nao e um pdf"))
