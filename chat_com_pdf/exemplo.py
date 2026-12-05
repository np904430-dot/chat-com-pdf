"""PDF de exemplo: gerado aqui mesmo, sem depender de arquivo de ninguém.

Serve para a demonstração na tela ("Testar com um PDF de exemplo") e para os testes.
"""

EXEMPLO_NOME = "vaga_estagio_ia_exemplo.pdf"

EXEMPLO_PAGINAS = [
    "Programa de Estágio em Inteligência Artificial. Vaga fictícia, criada para demonstrar o Chat com PDF.",
    "Requisitos: Python básico, SQL e inglês para leitura de documentação. "
    "Desejável: noções de modelos de linguagem e Git.",
    "Bolsa mensal de R$ 2.500, com vale-transporte e vale-refeição. "
    "Horário: seis horas por dia, modelo híbrido, com três dias no escritório.",
    "Inscrições abertas até 30 de janeiro. O processo seletivo tem teste online, "
    "entrevista com a equipe técnica e conversa final com o gestor.",
]

EXEMPLO_PERGUNTAS = [
    "Quanto é a bolsa?",
    "Quais são os requisitos?",
    "Até quando vão as inscrições?",
]


def criar_pdf(textos_por_pagina: list[str]) -> bytes:
    """Monta um PDF válido à mão: uma página por texto (string vazia = página sem texto).

    O texto vai em Helvetica com a codificação WinAnsi, então acentos do português funcionam.
    Linhas longas são quebradas em até 80 caracteres.
    """
    objetos: list[bytes] = []
    total = len(textos_por_pagina)
    # 1: catálogo, 2: árvore de páginas, 3: fonte, depois pares (página, conteúdo).
    kids = " ".join(f"{4 + 2 * i} 0 R" for i in range(total))
    objetos.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    objetos.append(f"<< /Type /Pages /Kids [{kids}] /Count {total} >>".encode())
    objetos.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    for i, texto in enumerate(textos_por_pagina):
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * i} 0 R >>".encode()
        )
        fluxo = _fluxo_de_texto(texto)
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


def pdf_de_exemplo() -> bytes:
    return criar_pdf(EXEMPLO_PAGINAS)


def _fluxo_de_texto(texto: str) -> bytes:
    if not texto:
        return b""
    linhas, atual = [], ""
    for palavra in texto.split():
        if atual and len(atual) + 1 + len(palavra) > 80:
            linhas.append(atual)
            atual = palavra
        else:
            atual = f"{atual} {palavra}".strip()
    linhas.append(atual)

    partes = [b"BT /F1 12 Tf 16 TL 72 720 Td"]
    for linha in linhas:
        seguro = linha.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        partes.append(b"(" + seguro.encode("cp1252") + b") Tj T*")
    partes.append(b"ET")
    return b" ".join(partes)
