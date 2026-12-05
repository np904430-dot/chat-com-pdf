"""Formatação do que aparece na tela: citações de página e palavras grifadas.

Fica separado do app para poder ser testado sem abrir o navegador.
Todo texto que vem de fora (PDF ou modelo) é escapado antes de virar HTML.
"""

import re
from html import escape

from .busca import normalizar

_CITACAO = re.compile(r"\(p(?:ág|ag)?\.\s*(\d+(?:\s*[,e–-]\s*\d+)*)\)", re.IGNORECASE)


def formatar_resposta(texto: str) -> str:
    """Escapa o texto do modelo e monta o HTML da bolha.

    Troca "(p. 3)" por uma etiqueta amarela de página, **negrito** por <strong> e
    quebras de linha por <br> (o markdown não é lido dentro de um bloco HTML).
    """
    seguro = escape(texto.strip(), quote=False)
    seguro = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", seguro)
    seguro = seguro.replace("\n", "<br>")
    return _CITACAO.sub(lambda m: f'<span class="cita">p. {m.group(1)}</span>', seguro)


def rotulo_fontes(quantidade: int) -> str:
    return "Ver a fonte no documento" if quantidade == 1 else f"Ver as {quantidade} fontes no documento"


def destacar(trecho: str, pergunta: str) -> str:
    """Escapa o trecho e grifa as palavras que também estão na pergunta (sem acento e caixa)."""
    termos = set(normalizar(pergunta))
    partes = re.split(r"(\w+)", trecho)
    saida = []
    for parte in partes:
        if parte and re.fullmatch(r"\w+", parte) and set(normalizar(parte)) & termos:
            saida.append(f"<mark>{escape(parte)}</mark>")
        else:
            saida.append(escape(parte))
    return "".join(saida)


def relevancia_relativa(pontuacoes: list[float]) -> list[int]:
    """Converte as notas do BM25 em porcentagem do maior valor, para a barra de relevância."""
    if not pontuacoes:
        return []
    maior = max(pontuacoes) or 1
    return [max(4, round(100 * p / maior)) for p in pontuacoes]
