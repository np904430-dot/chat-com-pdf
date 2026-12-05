"""Gera PDFs minúsculos para os testes, sem depender de arquivo de ninguém."""

import pytest


def criar_pdf(textos_por_pagina: list[str]) -> bytes:
    """Monta um PDF válido à mão: uma página por texto (string vazia = página sem texto)."""
    objetos: list[bytes] = []
    total = len(textos_por_pagina)
    # 1: catálogo, 2: árvore de páginas, 3: fonte, depois pares (página, conteúdo).
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(total))
    objetos.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objetos.append(f"<< /Type /Pages /Kids [{kids}] /Count {total} >>".encode())
    objetos.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    for i, texto in enumerate(textos_por_pagina):
        conteudo_id = 5 + 2 * i
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {conteudo_id} 0 R >>".encode()
        )
        if texto:
            seguro = texto.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            fluxo = f"BT /F1 12 Tf 72 720 Td ({seguro}) Tj ET".encode()
        else:
            fluxo = b""
        objetos.append(b"<< /Length %d >>\nstream\n" % len(fluxo) + fluxo + b"\nendstream")

    saida = bytearray(b"%PDF-1.4\n")
    posicoes = []
    for numero, corpo in enumerate(objetos, start=1):
        posicoes.append(len(saida))
        saida += b"%d 0 obj\n" % numero + corpo + b"\nendobj\n"
    inicio_xref = len(saida)
    saida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    for pos in posicoes:
        saida += b"%010d 00000 n \n" % pos
    saida += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objetos) + 1,
        inicio_xref,
    )
    return bytes(saida)


@pytest.fixture
def pdf_factory():
    return criar_pdf
