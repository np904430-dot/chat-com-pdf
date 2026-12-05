"""Leitura do PDF: transforma o arquivo numa lista de páginas com texto."""

from dataclasses import dataclass
from typing import BinaryIO

from pypdf import PdfReader
from pypdf.errors import PdfReadError


class PdfSemTexto(Exception):
    """O PDF não tem texto extraível (por exemplo, é uma digitalização)."""


class PdfInvalido(Exception):
    """O arquivo não pôde ser lido como PDF."""


@dataclass(frozen=True)
class Pagina:
    numero: int  # começa em 1, como o leitor de PDF mostra
    texto: str


def ler_paginas(arquivo: BinaryIO | str) -> list[Pagina]:
    """Extrai o texto de cada página. Ignora páginas vazias."""
    try:
        leitor = PdfReader(arquivo)
        paginas = []
        for indice, pagina in enumerate(leitor.pages, start=1):
            texto = (pagina.extract_text() or "").strip()
            if texto:
                paginas.append(Pagina(numero=indice, texto=texto))
    except PdfReadError as erro:
        raise PdfInvalido(f"Não consegui ler esse arquivo como PDF: {erro}") from erro

    if not paginas:
        raise PdfSemTexto(
            "Esse PDF não tem texto que dê para ler. Se ele for uma digitalização "
            "(foto das páginas), passe um OCR antes."
        )
    return paginas
